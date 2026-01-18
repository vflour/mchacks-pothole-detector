import json
import math
from typing import Optional, Tuple

import numpy as np

import rclpy
from rclpy.node import Node
from rclpy.duration import Duration

from std_msgs.msg import String
from sensor_msgs.msg import CameraInfo

import tf2_ros


def quat_to_rot(qx, qy, qz, qw) -> np.ndarray:
    # Rotation matrix from quaternion
    x, y, z, w = qx, qy, qz, qw
    xx, yy, zz = x*x, y*y, z*z
    xy, xz, yz = x*y, x*z, y*z
    wx, wy, wz = w*x, w*y, w*z
    return np.array([
        [1 - 2*(yy + zz),     2*(xy - wz),       2*(xz + wy)],
        [2*(xy + wz),         1 - 2*(xx + zz),   2*(yz - wx)],
        [2*(xz - wy),         2*(yz + wx),       1 - 2*(xx + yy)],
    ], dtype=float)


class WorldPointNode(Node):
    def __init__(self):
        super().__init__("pothole_world_point_node")

        self.declare_parameter("exit_topic", "/pothole_exit")
        self.declare_parameter("camera_info_topic", "/camera/camera_info")
        self.declare_parameter("world_topic", "/pothole_world")

        self.declare_parameter("base_frame", "base_link")
        self.declare_parameter("map_frame", "map")
        self.declare_parameter("ground_z_in_base", 0.0)  # plane z=0 in base frame (tune if base_link isn't on ground)
        self.declare_parameter("tf_timeout_sec", 0.2)

        self.exit_topic = self.get_parameter("exit_topic").value
        self.camera_info_topic = self.get_parameter("camera_info_topic").value
        self.world_topic = self.get_parameter("world_topic").value

        self.base_frame = self.get_parameter("base_frame").value
        self.map_frame = self.get_parameter("map_frame").value

        self.K: Optional[np.ndarray] = None
        self.camera_frame_id: Optional[str] = None

        self.sub_info = self.create_subscription(CameraInfo, self.camera_info_topic, self.on_info, 10)
        self.sub_exit = self.create_subscription(String, self.exit_topic, self.on_exit, 10)
        self.pub_world = self.create_publisher(String, self.world_topic, 10)

        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer, self)

    def on_info(self, msg: CameraInfo):
        if msg.k[0] == 0.0:
            self.get_logger().warn("CameraInfo K is zero; check camera driver.")
            return
        self.K = np.array(msg.k, dtype=float).reshape(3, 3)
        self.camera_frame_id = msg.header.frame_id or "camera_optical_frame"

    def pixel_to_cam_ray(self, u: float, v: float) -> np.ndarray:
        """
        Returns direction in camera frame (3,), not normalized, using pinhole intrinsics.
        Assumes optical frame convention: z forward, x right, y down.
        """
        assert self.K is not None
        fx = self.K[0, 0]
        fy = self.K[1, 1]
        cx = self.K[0, 2]
        cy = self.K[1, 2]
        x = (u - cx) / fx
        y = (v - cy) / fy
        # In optical frame: [x, y, 1] means forward
        d = np.array([x, y, 1.0], dtype=float)
        n = np.linalg.norm(d)
        return d / n if n > 1e-9 else d

    def lookup_tf(self, target: str, source: str, stamp) -> Tuple[np.ndarray, np.ndarray]:
        """
        Returns (R, t) where p_target = R * p_source + t
        """
        timeout = float(self.get_parameter("tf_timeout_sec").value)
        tfm = self.tf_buffer.lookup_transform(target, source, stamp, timeout=Duration(seconds=timeout))
        t = tfm.transform.translation
        q = tfm.transform.rotation
        R = quat_to_rot(q.x, q.y, q.z, q.w)
        trans = np.array([t.x, t.y, t.z], dtype=float)
        return R, trans

    def on_exit(self, msg: String):
        if self.K is None or self.camera_frame_id is None:
            self.get_logger().warn("No CameraInfo yet; can't localize.")
            return

        try:
            data = json.loads(msg.data)
            track_id = int(data["track_id"])
            u = float(data["u"])
            v = float(data["v"])
            sec = int(data["stamp_sec"])
            nsec = int(data["stamp_nanosec"])
        except Exception as e:
            self.get_logger().warn(f"Bad exit JSON: {e}")
            return

        stamp = rclpy.time.Time(seconds=sec, nanoseconds=nsec).to_msg()

        # 1) Ray in camera frame
        d_cam = self.pixel_to_cam_ray(u, v)

        # 2) Transform ray + camera origin into base_link
        try:
            R_bc, t_bc = self.lookup_tf(self.base_frame, self.camera_frame_id, stamp)
        except Exception as e:
            self.get_logger().warn(f"TF base<-camera unavailable: {e}")
            return

        # Ray direction in base: rotate only
        d_base = R_bc @ d_cam
        # Camera origin in base is translation
        o_base = t_bc

        # 3) Intersect with ground plane z = ground_z
        ground_z = float(self.get_parameter("ground_z_in_base").value)
        dz = float(d_base[2])
        if abs(dz) < 1e-6:
            self.get_logger().warn("Ray parallel to ground; can't intersect.")
            return

        t = (ground_z - float(o_base[2])) / dz
        if t <= 0:
            self.get_logger().warn("Intersection behind camera; check TF/pitch/camera frame.")
            return

        p_base = o_base + t * d_base  # (x,y,z) in base

        # 4) Transform base point into map frame using TF map<-base
        try:
            R_mb, t_mb = self.lookup_tf(self.map_frame, self.base_frame, stamp)
        except Exception as e:
            self.get_logger().warn(f"TF map<-base unavailable: {e}")
            return

        p_map = R_mb @ p_base + t_mb

        out = {
            "track_id": track_id,
            "x": float(p_map[0]),
            "y": float(p_map[1]),
            "z": float(p_map[2]),
            "frame": self.map_frame,
            "stamp_sec": sec,
            "stamp_nanosec": nsec,
        }
        s = String()
        s.data = json.dumps(out)
        self.pub_world.publish(s)

        self.get_logger().info(f"World point track={track_id} map(x,y)=({p_map[0]:.2f},{p_map[1]:.2f})")


def main():
    rclpy.init()
    node = WorldPointNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
