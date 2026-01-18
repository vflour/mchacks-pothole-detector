import json
import math
import os
import time
from typing import List, Dict, Any

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class PotholeStoreNode(Node):
    def __init__(self):
        super().__init__("pothole_store_node")

        self.declare_parameter("world_topic", "/pothole_world")
        self.declare_parameter("out_path", os.path.expanduser("~/.ros/potholes.json"))
        self.declare_parameter("dedupe_radius_m", 0.40)
        self.declare_parameter("flush_period_sec", 1.0)

        self.world_topic = self.get_parameter("world_topic").value
        self.out_path = self.get_parameter("out_path").value
        self.radius = float(self.get_parameter("dedupe_radius_m").value)

        self.points: List[Dict[str, Any]] = []

        self.sub = self.create_subscription(String, self.world_topic, self.on_world, 10)
        self.timer = self.create_timer(float(self.get_parameter("flush_period_sec").value), self.flush)

        os.makedirs(os.path.dirname(self.out_path), exist_ok=True)

    def is_duplicate(self, x: float, y: float) -> bool:
        r2 = self.radius * self.radius
        for p in self.points:
            dx = x - float(p["x"])
            dy = y - float(p["y"])
            if dx*dx + dy*dy <= r2:
                return True
        return False

    def on_world(self, msg: String):
        try:
            data = json.loads(msg.data)
            x = float(data["x"])
            y = float(data["y"])
        except Exception as e:
            self.get_logger().warn(f"Bad world JSON: {e}")
            return

        if self.is_duplicate(x, y):
            return

        data["id"] = f"pothole_{len(self.points)+1}"
        data["created_unix"] = time.time()
        self.points.append(data)
        self.get_logger().info(f"Stored pothole #{len(self.points)} at ({x:.2f}, {y:.2f})")

    def flush(self):
        payload = {
            "frame": "map",
            "count": len(self.points),
            "potholes": self.points,
            "updated_unix": time.time(),
        }
        tmp = self.out_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(payload, f, indent=2)
        os.replace(tmp, self.out_path)


def main():
    rclpy.init()
    node = PotholeStoreNode()
    try:
        rclpy.spin(node)
    finally:
        node.flush()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
