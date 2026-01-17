# Quick Start - Pothole Detector System

## 🚀 Option 1: Test ROS2 → Flask Connection (Fastest)

### Step 1: Start Flask API
```bash
cd backend/src
python run.py
```

### Step 2: Build and Test ROS2
```bash
# Run the automated build and test script
./build-and-test-ros2.sh
```

This will:
1. Build the ROS2 Docker image
2. Test the connection to Flask API
3. Upload a sample image

---

## 🐳 Option 2: Run Full Stack with Docker Compose

### Prerequisites
Make sure `backend/.env` is configured with your cloud storage credentials.

### Start Everything
```bash
# Start both Flask API and ROS2 processor
docker-compose -f docker-compose.full.yml up
```

### Test Mode
```bash
# ROS2 will send a test image on startup
RUN_TEST_MODE=1 docker-compose -f docker-compose.full.yml up
```

### Stop Everything
```bash
docker-compose -f docker-compose.full.yml down
```

---

## 🔧 Option 3: Manual Docker Commands

### Build ROS2 Image
```bash
docker build -f Dockerfile.ros2 -t pothole-ros2 .
```

### Run Test Mode (connects to local Flask)
```bash
docker run --rm \
  -e RUN_TEST_MODE=1 \
  -e FLASK_API_URL=http://host.docker.internal:5000 \
  pothole-ros2
```

### Run Normal Mode (ROS2 node)
```bash
docker run -it --rm pothole-ros2
```

---

## 📝 Project Structure

```
mchacks-pothole-detector/
├── backend/                      # Flask REST API
│   ├── src/
│   │   ├── app.py               # Flask app
│   │   ├── routes.py            # API endpoints
│   │   ├── run.py               # Entry point
│   │   └── db/                  # Storage backends
│   ├── requirements.txt
│   └── .env                     # Config (create from .env.example)
│
├── ros2_ws/                     # ROS2 workspace
│   └── src/
│       └── rc_image_processor/
│           └── rc_image_processor/
│               └── rc_server.py # ROS2 node
│
├── Dockerfile.ros2              # ROS2 container
├── docker-compose.full.yml      # Full stack
├── build-and-test-ros2.sh       # Build & test script
└── DOCKER_SETUP.md              # Full Docker docs
```

---

## 🧪 Testing

### Test Flask API Directly
```bash
cd backend/src
python client_example.py
```

Or open in browser:
```
http://localhost:5000/test.html
```

### Test ROS2 to Flask Connection
```bash
./build-and-test-ros2.sh
```

---

## 📊 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/test` | Test endpoint |
| POST | `/api/upload` | Upload base64 image |
| GET | `/api/images/<filename>` | Get image URL |
| DELETE | `/api/images/<filename>` | Delete image |

---

## 🔍 Troubleshooting

### Flask server won't start
```bash
cd backend
pip install -r requirements.txt
cd src
python run.py
```

### Docker build fails
```bash
# Clean build
docker build --no-cache -f Dockerfile.ros2 -t pothole-ros2 .
```

### Can't connect to Flask from Docker
- Linux/Windows: Use `http://host.docker.internal:5000`
- Between Docker containers: Use `http://flask-api:5000`

### Check logs
```bash
# Docker Compose logs
docker-compose -f docker-compose.full.yml logs -f

# Individual container
docker logs <container-id>
```

---

## 📚 Full Documentation

- **Flask API Setup**: `backend/README.md`
- **Docker Setup**: `DOCKER_SETUP.md`
- **Storage Backends**: `backend/QUICKSTART.md`

---

## 🎯 Next Steps

1. **Configure Cloud Storage**: Edit `backend/.env` with your credentials
2. **Test Connection**: Run `./build-and-test-ros2.sh`
3. **Deploy**: Use `docker-compose.full.yml` for production

---

Made with ❤️ for McHacks 2026
