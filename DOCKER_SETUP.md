# Pothole Detector - ROS2 Docker Setup

## Quick Start

### Build and Run ROS2 Image Processor

**Build the Docker image:**
```bash
docker build -f Dockerfile.ros2 -t pothole-ros2 .
```

**Run in test mode (sends test image to Flask API):**
```bash
# Make sure Flask server is running first
cd backend/src && python run.py

# In another terminal:
docker run --rm \
  -e RUN_TEST_MODE=1 \
  -e FLASK_API_URL=http://host.docker.internal:5000 \
  pothole-ros2
```

**Run as ROS2 node (normal mode):**
```bash
docker run -it --rm \
  --name ros2-processor \
  pothole-ros2
```

### Run Full Stack with Docker Compose

**Start both Flask API and ROS2 processor:**
```bash
# Make sure backend/.env is configured
docker-compose -f docker-compose.full.yml up
```

**Test mode (ROS2 sends test image on startup):**
```bash
RUN_TEST_MODE=1 docker-compose -f docker-compose.full.yml up
```

**Stop all services:**
```bash
docker-compose -f docker-compose.full.yml down
```

## Environment Variables

### ROS2 Container

- `RUN_TEST_MODE` - Set to `1` to test Flask API connection (default: `0`)
- `FLASK_API_URL` - URL of Flask API (default: `http://host.docker.internal:5000`)

### Flask API Container

See `backend/.env.example` for Flask API configuration.

## Manual Testing

**Test Flask API from ROS2 container:**
```bash
docker run --rm \
  -e RUN_TEST_MODE=1 \
  -e FLASK_API_URL=http://host.docker.internal:5000 \
  pothole-ros2
```

**Run ROS2 shell for debugging:**
```bash
docker run -it --rm pothole-ros2 /bin/bash

# Inside container:
source /opt/ros/jazzy/setup.bash
source /workspace/ros2_ws/install/setup.bash
ros2 run rc_image_processor rc_server
```

## Troubleshooting

### Cannot connect to Flask API

- **From Linux/Windows**: Use `http://host.docker.internal:5000`
- **From macOS**: Use `http://docker.for.mac.localhost:5000`
- **Between containers**: Use service name `http://flask-api:5000` (in docker-compose)

### Build fails

```bash
# Clean build
docker build --no-cache -f Dockerfile.ros2 -t pothole-ros2 .
```

### ROS2 package not found

```bash
# Rebuild workspace inside container
docker run -it --rm pothole-ros2 /bin/bash
cd /workspace/ros2_ws
colcon build --packages-select rc_image_processor
```

## Architecture

```
┌─────────────────────────────────────────┐
│  ROS2 Container (jazzy-desktop)         │
│  ┌───────────────────────────────────┐  │
│  │  rc_image_processor               │  │
│  │  - Subscribes to camera_topic     │  │
│  │  - Processes images               │  │
│  │  - Sends to Flask API             │  │
│  └──────────────┬────────────────────┘  │
└─────────────────┼───────────────────────┘
                  │ HTTP POST
                  ▼
┌─────────────────────────────────────────┐
│  Flask API Container                    │
│  ┌───────────────────────────────────┐  │
│  │  Flask REST API                   │  │
│  │  - Receives base64 images         │  │
│  │  - Stores to cloud (Azure/DO)    │  │
│  │  - Returns image URLs             │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

## Development Workflow

1. **Start Flask API** (for testing):
   ```bash
   cd backend/src
   python run.py
   ```

2. **Build ROS2 image**:
   ```bash
   docker build -f Dockerfile.ros2 -t pothole-ros2 .
   ```

3. **Test connection**:
   ```bash
   docker run --rm -e RUN_TEST_MODE=1 pothole-ros2
   ```

4. **Deploy full stack**:
   ```bash
   docker-compose -f docker-compose.full.yml up -d
   ```

## Production Deployment

```bash
# Build all images
docker-compose -f docker-compose.full.yml build

# Start in production mode
docker-compose -f docker-compose.full.yml up -d

# View logs
docker-compose -f docker-compose.full.yml logs -f

# Scale ROS2 processors (if needed)
docker-compose -f docker-compose.full.yml up -d --scale ros2-processor=3
```
