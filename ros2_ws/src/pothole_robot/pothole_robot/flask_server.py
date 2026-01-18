import io
import json
import os
import threading
from typing import Optional, Tuple

import numpy as np
from flask import Flask, jsonify, make_response, send_file

try:
    from PIL import Image
except ImportError:  # Pillow is used to render the map PNG
    Image = None

try:
    import rclpy
    from nav_msgs.msg import OccupancyGrid
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
except Exception as e:  # defer ROS import errors to runtime so /api/health reports them
    rclpy = None
    rclpy_import_error = e
else:
    rclpy_import_error = None

app = Flask(__name__)

OUT_PATH = os.environ.get("POTHOLE_JSON", os.path.expanduser("~/.ros/potholes.json"))
DEFAULT_HOST = os.environ.get("FLASK_HOST", "0.0.0.0")
DEFAULT_PORT = int(os.environ.get("FLASK_PORT", "5000"))


class MapListener(Node):
    """Keeps a copy of the most recent /map message and renders it to PNG."""

    def __init__(self):
        super().__init__("pothole_map_listener")

        self.declare_parameter("map_topic", "/map")
        topic = self.get_parameter("map_topic").get_parameter_value().string_value

        self._lock = threading.Lock()
        self._latest: Optional[OccupancyGrid] = None
        self._latest_unix: Optional[float] = None

        self.create_subscription(OccupancyGrid, topic, self.on_map, qos_profile_sensor_data)

    def on_map(self, msg: OccupancyGrid):
        with self._lock:
            self._latest = msg
            self._latest_unix = float(msg.header.stamp.sec) + float(msg.header.stamp.nanosec) * 1e-9

    def snapshot(self) -> Tuple[Optional[OccupancyGrid], Optional[float]]:
        with self._lock:
            return self._latest, self._latest_unix

    def metadata(self, msg: OccupancyGrid, updated_unix: Optional[float]):
        origin = msg.info.origin.position
        return {
            "width": int(msg.info.width),
            "height": int(msg.info.height),
            "resolution": float(msg.info.resolution),
            "origin": {"x": float(origin.x), "y": float(origin.y), "z": float(origin.z)},
            "updated_unix": updated_unix,
            "frame_id": msg.header.frame_id,
        }


_ros_started = False
_ros_error: Optional[Exception] = None
_ros_lock = threading.Lock()
_executor: Optional[SingleThreadedExecutor] = None
_map_listener: Optional[MapListener] = None


def ensure_ros_started():
    global _ros_started, _ros_error, _executor, _map_listener

    if _ros_started or _ros_error:
        return

    if rclpy is None:
        _ros_error = RuntimeError(f"rclpy is not available: {rclpy_import_error}")
        return

    with _ros_lock:
        if _ros_started or _ros_error:
            return
        try:
            rclpy.init()
            _map_listener = MapListener()
            _executor = SingleThreadedExecutor()
            _executor.add_node(_map_listener)
            thread = threading.Thread(target=_executor.spin, daemon=True, name="rclpy-executor")
            thread.start()
            _ros_started = True
        except Exception as exc:
            _ros_error = exc


def read_pothole_file():
    if not os.path.exists(OUT_PATH):
        return {"frame": "map", "count": 0, "potholes": [], "updated_unix": None}
    try:
        with open(OUT_PATH, "r") as f:
            return json.load(f)
    except Exception:
        return {"frame": "map", "count": 0, "potholes": [], "updated_unix": None}


def map_png_bytes():
    if _map_listener is None:
        return None, None
    msg, updated_unix = _map_listener.snapshot()
    if msg is None:
        return None, None
    if Image is None:
        raise RuntimeError("Pillow is required to render the map; install with `pip install pillow`.")

    height = int(msg.info.height)
    width = int(msg.info.width)
    data = np.array(msg.data, dtype=np.int16).reshape((height, width))

    # Occupied -> black, free -> white, unknown -> gray
    img = np.full((height, width), 200, dtype=np.uint8)
    img[data == 0] = 255
    img[data > 0] = 0

    # Flip vertically so origin (bottom-left) appears natural in the browser
    img = np.flipud(img)

    pil_img = Image.fromarray(img, mode="L")
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    buf.seek(0)

    meta = _map_listener.metadata(msg, updated_unix)
    return buf, meta


@app.get("/")
def home():
    ensure_ros_started()
    if _ros_error:
        return jsonify({"ok": False, "error": str(_ros_error)}), 500
    # Lightweight HTML with auto-refreshing map image
    return (
        "<!doctype html><html><head><title>Pothole Map</title>"
        "<style>body{font-family:sans-serif;margin:24px;background:#f5f5f5;}"
        "#map{border:1px solid #888;max-width:100%;height:auto;}</style>"
        "</head><body>"
        "<h2>Pothole Map (/map)</h2>"
        "<p>The image refreshes every 2s when new map data is available.</p>"
        "<img id='map' src='/map.png' alt='map'/>"
        "<script>setInterval(() => {"
        "const img=document.getElementById('map');"
        "const u=new URL(img.src, window.location.href);"
        "u.searchParams.set('t', Date.now());"
        "img.src=u.toString();"
        "}, 2000);</script>"
        "</body></html>"
    )


@app.get("/api/health")
def health():
    ensure_ros_started()
    status = {"ok": _ros_error is None, "ros_started": _ros_started, "has_map": False}
    if _map_listener:
        msg, _ = _map_listener.snapshot()
        status["has_map"] = msg is not None
    if _ros_error:
        status["error"] = str(_ros_error)
    return jsonify(status), (200 if _ros_error is None else 500)


@app.get("/api/potholes")
def get_potholes():
    return jsonify(read_pothole_file())


@app.post("/api/clear")
def clear():
    if os.path.exists(OUT_PATH):
        os.remove(OUT_PATH)
    return jsonify({"ok": True})


@app.get("/api/map")
def map_meta():
    ensure_ros_started()
    if _ros_error:
        return jsonify({"ok": False, "error": str(_ros_error)}), 500
    if _map_listener is None:
        return jsonify({"ok": False, "error": "ROS has not been started"}), 503
    msg, updated_unix = _map_listener.snapshot()
    if msg is None:
        return jsonify({"ok": False, "error": "No /map messages received yet"}), 503
    return jsonify({"ok": True, "map": _map_listener.metadata(msg, updated_unix)})


@app.get("/map.png")
def map_png():
    ensure_ros_started()
    if _ros_error:
        return jsonify({"ok": False, "error": str(_ros_error)}), 500
    buf, meta = map_png_bytes()
    if buf is None:
        return jsonify({"ok": False, "error": "No /map messages received yet"}), 503
    resp = make_response(send_file(buf, mimetype="image/png"))
    resp.headers["Cache-Control"] = "no-store"
    if meta:
        resp.headers["X-Map-Resolution"] = str(meta.get("resolution"))
        resp.headers["X-Map-Width"] = str(meta.get("width"))
        resp.headers["X-Map-Height"] = str(meta.get("height"))
    return resp


def main():
    ensure_ros_started()
    app.run(host=DEFAULT_HOST, port=DEFAULT_PORT, debug=False)


if __name__ == "__main__":
    main()
