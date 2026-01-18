import json
import time
from dataclasses import dataclass
from typing import List, Tuple, Dict, Optional

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from sensor_msgs.msg import Image
from std_msgs.msg import String
from vision_msgs.msg import Detection2DArray, Detection2D, BoundingBox2D, ObjectHypothesisWithPose

try:
    from cv_bridge import CvBridge
    import cv2
    import numpy as np
except ImportError:
    CvBridge = None

# Optional YOLO (recommended)
try:
    from ultralytics import YOLO
except Exception:
    YOLO = None


@dataclass
class Track:
    track_id: int
    bbox_xyxy: Tuple[float, float, float, float]
    last_seen_ns: int
    missing_frames: int = 0


def iou(a, b) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)
    iw = max(0.0, inter_x2 - inter_x1)
    ih = max(0.0, inter_y2 - inter_y1)
    inter = iw * ih
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, ay2 - ay1)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


class PotholeVisionNode(Node):
    def __init__(self):
        super().__init__("pothole_vision_node")

        if CvBridge is None:
            raise RuntimeError("cv_bridge/opencv not available. Install ROS cv_bridge + python3-opencv.")

        # Params
        self.declare_parameter("image_topic", "/camera/image_raw")
        self.declare_parameter("detections_topic", "/pothole_detections")
        self.declare_parameter("exit_topic", "/pothole_exit")

        self.declare_parameter("use_yolo", True)
        self.declare_parameter("yolo_model_path", "pothole.pt")  # you must provide a trained model
        self.declare_parameter("yolo_conf", 0.4)
        self.declare_parameter("pothole_class_id", -1)  # -1 means accept all classes

        self.declare_parameter("track_iou_thresh", 0.3)
        self.declare_parameter("exit_missing_frames", 3)
        self.declare_parameter("exit_y_ratio", 0.80)  # last seen y center must be in bottom 20%
        self.declare_parameter("publish_debug_log", True)

        self.image_topic = self.get_parameter("image_topic").get_parameter_value().string_value
        self.detections_topic = self.get_parameter("detections_topic").get_parameter_value().string_value
        self.exit_topic = self.get_parameter("exit_topic").get_parameter_value().string_value

        self.bridge = CvBridge()

        self.pub_det = self.create_publisher(Detection2DArray, self.detections_topic, 10)
        self.pub_exit = self.create_publisher(String, self.exit_topic, 10)

        self.sub_img = self.create_subscription(Image, self.image_topic, self.on_image, qos_profile_sensor_data)

        # YOLO setup (optional)
        self.use_yolo = self.get_parameter("use_yolo").get_parameter_value().bool_value
        self.model = None
        if self.use_yolo:
            if YOLO is None:
                self.get_logger().warn("ultralytics not installed; set use_yolo:=false or install ultralytics.")
                self.use_yolo = False
            else:
                model_path = self.get_parameter("yolo_model_path").get_parameter_value().string_value
                self.model = YOLO(model_path)

        # Tracking state
        self.tracks: Dict[int, Track] = {}
        self.next_id: int = 1
        self.last_img_wh: Optional[Tuple[int, int]] = None

    def detect_potholes(self, frame_bgr) -> List[Tuple[Tuple[float, float, float, float], float]]:
        """
        Returns list of (bbox_xyxy, confidence)
        """
        h, w = frame_bgr.shape[:2]
        self.last_img_wh = (w, h)

        if self.use_yolo and self.model is not None:
            conf = float(self.get_parameter("yolo_conf").value)
            class_id = int(self.get_parameter("pothole_class_id").value)

            res = self.model(frame_bgr, conf=conf, verbose=False)[0]
            out = []
            if res.boxes is None:
                return out
            boxes = res.boxes.xyxy.cpu().numpy()
            confs = res.boxes.conf.cpu().numpy()
            clss = res.boxes.cls.cpu().numpy().astype(int)

            for (x1, y1, x2, y2), c, k in zip(boxes, confs, clss):
                if class_id >= 0 and k != class_id:
                    continue
                out.append(((float(x1), float(y1), float(x2), float(y2)), float(c)))
            return out

        # Fallback: very naive “dark blob” detector (placeholder)
        # You should replace this with a trained detector.
        import cv2
        import numpy as np

        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (7, 7), 0)
        _, th = cv2.threshold(blur, 60, 255, cv2.THRESH_BINARY_INV)
        th = cv2.morphologyEx(th, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8), iterations=1)

        cnts, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        out = []
        for c in cnts:
            area = cv2.contourArea(c)
            if area < 600:  # tune
                continue
            x, y, bw, bh = cv2.boundingRect(c)
            out.append(((float(x), float(y), float(x + bw), float(y + bh)), 0.5))
        return out

    def update_tracks(self, dets: List[Tuple[Tuple[float, float, float, float], float]], stamp_ns: int):
        iou_thresh = float(self.get_parameter("track_iou_thresh").value)

        assigned_track_ids = set()
        assigned_det_idx = set()

        # Greedy match by IOU
        track_items = list(self.tracks.items())
        for tid, trk in track_items:
            best_i = -1
            best_iou = 0.0
            for i, (bbox, _) in enumerate(dets):
                if i in assigned_det_idx:
                    continue
                v = iou(trk.bbox_xyxy, bbox)
                if v > best_iou:
                    best_iou = v
                    best_i = i
            if best_i >= 0 and best_iou >= iou_thresh:
                bbox, _conf = dets[best_i]
                trk.bbox_xyxy = bbox
                trk.last_seen_ns = stamp_ns
                trk.missing_frames = 0
                assigned_track_ids.add(tid)
                assigned_det_idx.add(best_i)

        # New tracks for unmatched detections
        for i, (bbox, _conf) in enumerate(dets):
            if i in assigned_det_idx:
                continue
            tid = self.next_id
            self.next_id += 1
            self.tracks[tid] = Track(track_id=tid, bbox_xyxy=bbox, last_seen_ns=stamp_ns, missing_frames=0)
            assigned_track_ids.add(tid)

        # Increase missing for tracks not seen this frame
        for tid, trk in list(self.tracks.items()):
            if tid not in assigned_track_ids:
                trk.missing_frames += 1

    def publish_exit_events(self, header, now_w: int, now_h: int):
        exit_missing = int(self.get_parameter("exit_missing_frames").value)
        exit_y_ratio = float(self.get_parameter("exit_y_ratio").value)

        to_delete = []
        for tid, trk in self.tracks.items():
            if trk.missing_frames == exit_missing:
                # last bbox center
                x1, y1, x2, y2 = trk.bbox_xyxy
                cx = 0.5 * (x1 + x2)
                cy = 0.5 * (y1 + y2)

                if cy >= exit_y_ratio * now_h:
                    # "Bottom edge x coordinate": use last seen x center, force v=H-1
                    msg = {
                        "track_id": int(tid),
                        "u": float(cx),
                        "v": float(now_h - 1),
                        "stamp_sec": int(header.stamp.sec),
                        "stamp_nanosec": int(header.stamp.nanosec),
                    }
                    s = String()
                    s.data = json.dumps(msg)
                    self.pub_exit.publish(s)

                    if bool(self.get_parameter("publish_debug_log").value):
                        self.get_logger().info(f"EXIT track={tid} u={cx:.1f} v={now_h-1}")

                    # Optionally delete track after exit
                    to_delete.append(tid)

            # cleanup stale tracks
            if trk.missing_frames > max(exit_missing + 10, 30):
                to_delete.append(tid)

        for tid in set(to_delete):
            self.tracks.pop(tid, None)

    def publish_detections(self, header, dets_with_conf: List[Tuple[Tuple[float, float, float, float], float]]):
        msg = Detection2DArray()
        msg.header = header

        # map detections to tracks by IOU (approx) for IDs in message
        # We'll just assign the nearest track id by IOU.
        for bbox, conf in dets_with_conf:
            det = Detection2D()
            det.header = header

            x1, y1, x2, y2 = bbox
            cx = 0.5 * (x1 + x2)
            cy = 0.5 * (y1 + y2)
            w = max(1.0, x2 - x1)
            h = max(1.0, y2 - y1)

            bb = BoundingBox2D()
            bb.center.position.x = float(cx)
            bb.center.position.y = float(cy)
            bb.size_x = float(w)
            bb.size_y = float(h)
            det.bbox = bb

            hyp = ObjectHypothesisWithPose()
            hyp.hypothesis.class_id = "pothole"
            hyp.hypothesis.score = float(conf)
            det.results.append(hyp)

            msg.detections.append(det)

        self.pub_det.publish(msg)

    def on_image(self, img_msg: Image):
        frame = self.bridge.imgmsg_to_cv2(img_msg, desired_encoding="bgr8")
        h, w = frame.shape[:2]

        dets = self.detect_potholes(frame)  # [(bbox, conf)]
        stamp_ns = int(img_msg.header.stamp.sec) * 1_000_000_000 + int(img_msg.header.stamp.nanosec)

        self.update_tracks(dets, stamp_ns)
        self.publish_detections(img_msg.header, dets)
        self.publish_exit_events(img_msg.header, w, h)


def main():
    rclpy.init()
    node = PotholeVisionNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
