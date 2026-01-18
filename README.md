# React + Flask (Dev Setup)

## Quick start (recommended)

First-time setup:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Then, from the repo root:

```bash
npm install
npm run dev
```

Open the Vite URL printed in the terminal (usually `http://127.0.0.1:5173/`).

## Backend (Flask)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Backend runs at `http://127.0.0.1:5000`.

### One-command start (Flask + rosbridge)

If you want the backend to start rosbridge + Flask together:

```bash
cd backend
chmod +x start_with_rosbridge.sh
./start_with_rosbridge.sh
```

This will run rosbridge using [backend/rosbridge_params.yaml](backend/rosbridge_params.yaml) (Jazzy-safe) and then start the Flask server with `ENABLE_ROSBRIDGE=true`.

## ROS2 (optional)

The Flask backend can connect to ROS2 topics via a rosbridge websocket server.

1) Install + start rosbridge in your ROS2 environment.

Install (Ubuntu apt, Jazzy):

```bash
sudo apt update
sudo apt install ros-jazzy-rosbridge-server
```

Start rosbridge:

On ROS2 Jazzy, `rosbridge_websocket` may crash if `delay_between_messages` is set as an integer (`0`) instead of a float (`0.0`). This repo includes a params file with the correct type.

```bash
source /opt/ros/jazzy/setup.bash

# Reliable on Jazzy (uses the float-typed workaround param):
ros2 run rosbridge_server rosbridge_websocket --ros-args --params-file backend/rosbridge_params.yaml

# Alternatively, if your system's launch file works for you:
# ros2 launch rosbridge_server rosbridge_websocket_launch.xml
```

2) Enable the integration when running Flask:

```bash
cd backend
source .venv/bin/activate
pip install -r requirements.txt

export ENABLE_ROSBRIDGE=true
export ROSBRIDGE_HOST=127.0.0.1
export ROSBRIDGE_PORT=9090
export ROSBRIDGE_TOPIC=/chatter
export ROSBRIDGE_MESSAGE_TYPE=std_msgs/msg/String

# Optional: keep publishing /cmd_vel at a steady rate (useful if your base
# controller expects 10-20Hz commands). When idle, the backend will publish zeros.
export ROSBRIDGE_CMD_VEL_STREAM=true
export ROSBRIDGE_CMD_VEL_STREAM_HZ=20
export ROSBRIDGE_CMD_VEL_IDLE_TIMEOUT_S=0.25

# Map + odom + TF (RViz-style 2D view)
export ROSBRIDGE_MAP_TOPIC=/map
export ROSBRIDGE_MAP_MESSAGE_TYPE=nav_msgs/msg/OccupancyGrid
export ROSBRIDGE_ODOM_TOPIC=/odom
export ROSBRIDGE_ODOM_MESSAGE_TYPE=nav_msgs/msg/Odometry
export ROSBRIDGE_TF_TOPIC=/tf
export ROSBRIDGE_TF_MESSAGE_TYPE=tf2_msgs/msg/TFMessage
export ROSBRIDGE_TF_STATIC_TOPIC=/tf_static
export ROSBRIDGE_TF_STATIC_MESSAGE_TYPE=tf2_msgs/msg/TFMessage

python app.py
```

Endpoints:
- `GET /api/ros/status`
- `GET /api/ros/latest`
- `GET /api/ros/map` (latest `/map` OccupancyGrid)
- `GET /api/ros/odom` (latest `/odom` Odometry)
- `GET /api/ros/tf` (latest `/tf` + `/tf_static`)
- `GET /api/ros/robot_pose_2d` (robot pose in map frame when TF available)
- `POST /api/ros/publish` with body like `{ "message": { "data": "hello" } }`
- `POST /api/ros/cmd_vel` with body like `{ "linear_x": 0.1, "angular_z": 0.0 }`
- `POST /api/ros/cmd_vel/hold` (press-and-hold) with body like `{ "linear_x": 0.1, "angular_z": 0.0 }`
- `POST /api/ros/cmd_vel/release` (release to stop)

Performance knobs (useful if `/cmd_vel` feels laggy):
- Disable heavy subscriptions: `ROSBRIDGE_SUBSCRIBE_MAP=false`, `ROSBRIDGE_SUBSCRIBE_TF=false`, etc.
    This reduces traffic over the rosbridge websocket.

### Expected ROS2 topics

For the 2D map UI to align like RViz, you typically need:

- `/map` (nav_msgs/OccupancyGrid)
- `/odom` (nav_msgs/Odometry)
- `/tf` and `/tf_static` (tf2_msgs/TFMessage), providing at least `map -> odom`

If TF is missing, the UI will still draw the robot pose from `/odom` but will show a warning that it may not align with the map.

## Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://127.0.0.1:5173`.

### API calls

The frontend calls `/api/health`. In dev, Vite proxies `/api` to the Flask backend.


# Start the camera

./run_webcam.sh --headless --device /dev/video0 --dnn-target opencl-fp16 --net-width 320 --net-height 256 --print-every 10 --send-exited --server-url http://192.168.1.124:5000


# If you don't see the topics
ros2 daemon stop

pkill -f _ros2_daemon || true
sudo pkill -f _ros2_daemon || true

rm -rf ~/.ros/ros2cli

ros2 daemon start

ros2 topic list
ros2 node list