#!/bin/bash

# Quick start script for the Flask server

echo "================================"
echo "Pothole Detector Flask Server"
echo "================================"
echo ""

# Check if we're in the right directory
if [ ! -f "run.py" ]; then
    echo "Error: Please run this script from the backend/src directory"
    exit 1
fi

# Check if .env file exists
if [ ! -f "../.env" ]; then
    echo "⚠️  Warning: .env file not found"
    echo "Creating .env from .env.example..."
    if [ -f "../.env.example" ]; then
        cp ../.env.example ../.env
        echo "✓ .env file created"
        echo ""
        echo "⚠️  IMPORTANT: Edit backend/.env and add your cloud storage credentials"
        echo ""
    else
        echo "Error: .env.example not found"
        exit 1
    fi
fi

# Check if virtual environment exists
if [ ! -d "../venv" ]; then
    echo "No virtual environment found. Creating one..."
    python3 -m venv ../venv
    echo "✓ Virtual environment created"
    echo ""
fi

# Activate virtual environment
echo "Activating virtual environment..."
source ../venv/bin/activate

# Check if dependencies are installed
echo "Checking dependencies..."
if ! python -c "import flask" 2>/dev/null; then
    echo "Installing dependencies..."
    pip install -r ../requirements.txt
    echo "✓ Dependencies installed"
    echo ""
else
    echo "✓ Dependencies already installed"
    echo ""
fi

# Load environment variables
if [ -f "../.env" ]; then
    export $(cat ../.env | grep -v '^#' | xargs)
fi

echo "Starting Flask server..."
echo "Host: ${FLASK_HOST:-0.0.0.0}"
echo "Port: ${FLASK_PORT:-5000}"
echo "Storage Provider: ${STORAGE_PROVIDER:-azure}"
echo ""
echo "Press Ctrl+C to stop the server"
echo "================================"
echo ""

# Run the server
python run.py
