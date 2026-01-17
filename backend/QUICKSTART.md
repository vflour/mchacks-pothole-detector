# Flask Server Quick Start Guide

## 🚀 What Was Created

A complete Flask REST API server with cloud storage integration (Azure & DigitalOcean).

### 📁 Project Structure
```
backend/
├── src/
│   ├── app.py              # Flask application factory
│   ├── routes.py           # API endpoints
│   ├── run.py              # Development server entry point
│   ├── start.sh            # Quick start script
│   ├── test_setup.py       # Setup verification script
│   ├── client_example.py   # Example API client
│   └── db/                 # Storage backend modules
│       ├── __init__.py
│       ├── storage_backend.py
│       ├── azure_backend.py
│       ├── digitalocean_backend.py
│       └── image_storage.py
├── requirements.txt        # Python dependencies
├── .env.example           # Example environment variables
├── .gitignore             # Git ignore rules
├── Dockerfile             # Docker container definition
├── docker-compose.yml     # Docker Compose configuration
└── README.md              # Full documentation
```

## ⚡ Quick Start (3 Steps)

### 1. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your credentials
nano .env  # or use your favorite editor
```

**For Azure (recommended):**
```bash
STORAGE_PROVIDER=azure
AZURE_STORAGE_ACCOUNT=your-account-name
AZURE_STORAGE_KEY=your-account-key
AZURE_CONTAINER_NAME=pothole-images
```

### 3. Start the Server
```bash
cd src
python run.py
```

Or use the convenience script:
```bash
cd src
./start.sh
```

The server will be running at `http://localhost:5000`

## 🧪 Test the Server

### Option 1: Using the test script
```bash
cd src
python test_setup.py
```

### Option 2: Using the example client
```bash
cd src
python client_example.py
```

### Option 3: Using curl
```bash
# Health check
curl http://localhost:5000/health

# API info
curl http://localhost:5000/

# Test endpoint
curl http://localhost:5000/api/test

# Upload a sample image (tiny 1x1 pixel)
curl -X POST http://localhost:5000/api/upload \
  -H "Content-Type: application/json" \
  -d '{
    "image": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAv/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEBAQAAAAAAAAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwCwAA8A/9k=",
    "content_type": "image/jpeg"
  }'
```

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/` | API info |
| GET | `/api/test` | Test endpoint |
| POST | `/api/upload` | Upload base64 image |
| GET | `/api/images/<filename>` | Get image URL |
| DELETE | `/api/images/<filename>` | Delete image |

## 🐳 Docker Deployment

### Build and run with Docker
```bash
# Build the image
docker build -t pothole-api .

# Run the container
docker run -p 5000:5000 --env-file .env pothole-api
```

### Or use Docker Compose
```bash
# Start the service
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the service
docker-compose down
```

## 🔧 Configuration

All configuration is done via environment variables in `.env`:

```bash
# Flask Settings
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
FLASK_DEBUG=True

# Storage Provider (azure or digitalocean)
STORAGE_PROVIDER=azure
STORAGE_FOLDER_PREFIX=pothole-images

# Azure Configuration
AZURE_STORAGE_ACCOUNT=your-account-name
AZURE_STORAGE_KEY=your-account-key
AZURE_CONTAINER_NAME=pothole-images

# DigitalOcean Configuration (if using DO)
# DO_SPACE_NAME=your-space-name
# DO_REGION=nyc3
# DO_ACCESS_KEY=your-access-key
# DO_SECRET_KEY=your-secret-key
```

## 📝 Example Usage (Python)

```python
import requests
import base64

# Upload an image
with open('pothole.jpg', 'rb') as f:
    image_data = base64.b64encode(f.read()).decode('utf-8')

response = requests.post('http://localhost:5000/api/upload', json={
    'image': f'data:image/jpeg;base64,{image_data}',
    'content_type': 'image/jpeg'
})

result = response.json()
print(f"Uploaded: {result['data']['url']}")

# Get image URL
filename = result['data']['filename']
response = requests.get(f'http://localhost:5000/api/images/{filename}')
print(response.json())

# Delete image
response = requests.delete(f'http://localhost:5000/api/images/{filename}')
print(response.json())
```

## 🔍 Troubleshooting

### Server won't start
- Check if port 5000 is already in use: `lsof -i :5000`
- Verify dependencies are installed: `pip list | grep -i flask`
- Check .env file exists and has correct format

### Upload fails
- Verify cloud storage credentials in .env
- Check that the storage container/space exists
- Ensure base64 image is properly formatted

### Connection errors
- Make sure server is running: `curl http://localhost:5000/health`
- Check firewall settings
- Verify correct host/port configuration

## 📚 Next Steps

1. **Set up your cloud storage**
   - Azure: Create a storage account and container
   - DigitalOcean: Create a Space

2. **Configure credentials** in `.env`

3. **Test the endpoints** using the example client

4. **Integrate with your frontend** or ROS2 system

5. **Deploy** using Docker or your preferred method

## 💡 Tips

- Use environment variables for all sensitive data
- Keep `.env` out of version control (already in .gitignore)
- Use the Azure backend for enterprise applications
- Use DigitalOcean for simpler, cost-effective storage
- Monitor your cloud storage costs
- Enable CORS if calling from a web frontend (already configured)

## 🆘 Need Help?

Check the full documentation in `README.md` or the storage backend docs in `../prototype/server/IMAGE_STORAGE_README.md`.
