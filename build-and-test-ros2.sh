#!/bin/bash

# Build and test script for ROS2 Docker container

set -e

echo "================================"
echo "ROS2 Image Processor - Build & Test"
echo "================================"
echo ""

# Build the Docker image
echo "1. Building Docker image..."
docker build -f Dockerfile.ros2 -t pothole-ros2 .

if [ $? -eq 0 ]; then
    echo "✓ Docker image built successfully"
else
    echo "✗ Docker build failed"
    exit 1
fi

echo ""
echo "2. Checking if Flask API is running..."

# Check if Flask server is running
if curl -s http://localhost:5000/health > /dev/null 2>&1; then
    echo "✓ Flask API is running"
    
    echo ""
    echo "3. Testing ROS2 to Flask API connection..."
    echo "================================"
    echo ""
    
    # Run container in test mode with host network (for Linux)
    docker run --rm \
        --network host \
        -e RUN_TEST_MODE=1 \
        -e FLASK_API_URL=http://localhost:5000 \
        pothole-ros2
    
    echo ""
    echo "================================"
    echo "✓ Test completed successfully!"
    echo "================================"
    
else
    echo "⚠️  Flask API is not running"
    echo ""
    echo "Start the Flask server first:"
    echo "  cd backend/src && python run.py"
    echo ""
    echo "Or use docker-compose to start everything:"
    echo "  docker-compose -f docker-compose.full.yml up"
    exit 1
fi

echo ""
echo "To run the ROS2 node normally:"
echo "  docker run -it --rm pothole-ros2"
echo ""
echo "To run full stack:"
echo "  docker-compose -f docker-compose.full.yml up"
