#!/bin/bash

# Quick run script for ROS2 container

MODE=${1:-normal}

case $MODE in
    test)
        echo "Running ROS2 in TEST mode (sends test image to Flask API)..."
        docker run --rm \
            --network host \
            -e RUN_TEST_MODE=1 \
            -e FLASK_API_URL=http://localhost:5000 \
            pothole-ros2
        ;;
    normal)
        echo "Running ROS2 in NORMAL mode (ROS2 node)..."
        docker run -it --rm \
            --name ros2-processor \
            pothole-ros2
        ;;
    shell)
        echo "Opening shell in ROS2 container..."
        docker run -it --rm pothole-ros2 /bin/bash
        ;;
    *)
        echo "Usage: $0 [test|normal|shell]"
        echo ""
        echo "  test   - Test Flask API connection"
        echo "  normal - Run ROS2 node (default)"
        echo "  shell  - Open bash shell in container"
        exit 1
        ;;
esac
