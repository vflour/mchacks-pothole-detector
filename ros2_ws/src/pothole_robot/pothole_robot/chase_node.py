import math
from typing import Optional

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from vision_msgs.msg import Detection2DArray


class PotholeChaseNode(Node):
    def __init__(self):
        super().__init__("pothole_chase_node")

        self.declare_parameter("detections_topic", "/pothole_detections")
        self.declare_parameter("cmd_vel_topic", "/cmd_vel")

        self.declare_parameter("image_width", 640)   # set to your camera width
        self.declare_parameter("kp_ang", 1.2)
        self.declare_parameter("max_ang", 1.2)
        self.declare_parameter("fwd_speed", 0.25)
        self.declare_parameter("stop_y_ratio", 0.90)  # stop when bbox center reaches bottom area
        self.declare_parameter("enabled", False)      # start disabled for safety

        self.image_width = int(self.get_parameter("image_width").value)

        self.pub = self.create_publisher(Twist, self.get_parameter("cmd_vel_topic").value, 10)
        self.sub = self.create_subscription(Detection2DArray, self.get_parameter("detections_topic").value, self.on_det, 10)

    def on_det(self, msg: Detection2DArray):
        if not bool(self.get_parameter("enabled").value):
            return

        if not msg.detections:
            # no pothole => stop (or you could rotate/search)
            self.pub.publish(Twist())
            return

        # pick the "closest" pothole: largest bbox area
        best = None
        best_area = -1.0
        for d in msg.detections:
            area = float(d.bbox.size_x) * float(d.bbox.size_y)
            if area > best_area:
                best_area = area
                best = d

        if best is None:
            self.pub.publish(Twist())
            return

        u = float(best.bbox.center.position.x)
        v = float(best.bbox.center.position.y)

        # normalized horizontal error (-1 left, +1 right) assuming u=0 left
        err = (u - (self.image_width / 2.0)) / (self.image_width / 2.0)

        kp = float(self.get_parameter("kp_ang").value)
        max_ang = float(self.get_parameter("max_ang").value)
        fwd = float(self.get_parameter("fwd_speed").value)
        stop_y_ratio = float(self.get_parameter("stop_y_ratio").value)

        t = Twist()
        t.angular.z = float(max(-max_ang, min(max_ang, -kp * err)))  # negative to steer toward target
        t.linear.x = fwd

        # If it's at the bottom, stop (you can replace this with a “mark & continue” behavior)
        # NOTE: we don't know image height here; if you want this, pass image_height param too.
        # For now, just let it keep going.

        self.pub.publish(t)


def main():
    rclpy.init()
    node = PotholeChaseNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
