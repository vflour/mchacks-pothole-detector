# Pothole Detector Backend

Flask REST API server for the pothole detector application with cloud storage integration.

## Project Structure

```
backend/
├── src/
│   ├── app.py              # Flask application factory
│   ├── routes.py           # API route definitions
│   ├── run.py              # Application entry point
│   └── db/                 # Storage backend modules
│       ├── __init__.py
│       ├── storage_backend.py
│       ├── azure_backend.py
│       ├── digitalocean_backend.py
│       └── image_storage.py
├── requirements.txt        # Python dependencies
├── .env.example           # Example environment variables
├── .gitignore             # Git ignore rules
└── README.md              # This file
```

## Setup

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure Environment

Copy the example environment file and configure it:

```bash
cp .env.example .env
```

Edit `.env` and set your cloud storage credentials:

**For Azure Blob Storage:**
```bash
STORAGE_PROVIDER=azure
AZURE_STORAGE_ACCOUNT=your-account-name
AZURE_STORAGE_KEY=your-account-key
AZURE_CONTAINER_NAME=pothole-images
```

**For DigitalOcean Spaces:**
```bash
STORAGE_PROVIDER=digitalocean
DO_SPACE_NAME=your-space-name
DO_REGION=nyc3
DO_ACCESS_KEY=your-access-key
DO_SECRET_KEY=your-secret-key
```

### 3. Run the Server

**Development:**
```bash
cd src
python run.py
```

**Production (with Gunicorn):**
```bash
cd src
gunicorn -w 4 -b 0.0.0.0:5000 'app:create_app()'
```

The server will start on `http://localhost:5000`

## API Endpoints

### Health Check
```
GET /health
```
Returns the health status of the API.

**Response:**
```json
{
  "status": "healthy"
}
```

### Root
```
GET /
```
Returns API information and available endpoints.

### Upload Image
```
POST /api/upload
```
Upload a base64 encoded image to cloud storage.

**Request Body:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
  "content_type": "image/jpeg",
  "filename": "pothole-001.jpg"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Image uploaded successfully",
  "data": {
    "url": "https://...",
    "filename": "pothole-images/20260117_123456_abc123.jpg",
    "size": 45678,
    "content_type": "image/jpeg"
  }
}
```

### Get Image URL
```
GET /api/images/<filename>
```
Get the URL for a stored image.

**Response:**
```json
{
  "success": true,
  "filename": "pothole-images/20260117_123456_abc123.jpg",
  "url": "https://..."
}
```

### Delete Image
```
DELETE /api/images/<filename>
```
Delete a stored image.

**Response:**
```json
{
  "success": true,
  "message": "Image pothole-images/20260117_123456_abc123.jpg deleted successfully"
}
```

### Test Endpoint
```
GET /api/test
```
Test endpoint to verify the API is working.

**Response:**
```json
{
  "success": true,
  "message": "API is working!",
  "storage_provider": "azure"
}
```

## Testing with cURL

### Upload an Image
```bash
curl -X POST http://localhost:5000/api/upload \
  -H "Content-Type: application/json" \
  -d '{
    "image": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
    "content_type": "image/jpeg"
  }'
```

### Get Image URL
```bash
curl http://localhost:5000/api/images/pothole-images/20260117_123456_abc123.jpg
```

### Delete Image
```bash
curl -X DELETE http://localhost:5000/api/images/pothole-images/20260117_123456_abc123.jpg
```

## Testing with Python

```python
import requests
import base64

# Read and encode an image
with open('pothole.jpg', 'rb') as f:
    image_data = base64.b64encode(f.read()).decode('utf-8')

# Upload
response = requests.post('http://localhost:5000/api/upload', json={
    'image': f'data:image/jpeg;base64,{image_data}',
    'content_type': 'image/jpeg'
})

result = response.json()
print(result)

# Get the uploaded image URL
filename = result['data']['filename']
response = requests.get(f'http://localhost:5000/api/images/{filename}')
print(response.json())
```

## Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `FLASK_HOST` | Server host | `0.0.0.0` | No |
| `FLASK_PORT` | Server port | `5000` | No |
| `FLASK_DEBUG` | Debug mode | `True` | No |
| `STORAGE_PROVIDER` | Storage backend (`azure` or `digitalocean`) | `azure` | No |
| `STORAGE_FOLDER_PREFIX` | Folder prefix for images | `pothole-images` | No |
| `AZURE_STORAGE_ACCOUNT` | Azure storage account name | - | Yes (if using Azure) |
| `AZURE_STORAGE_KEY` | Azure storage account key | - | Yes (if using Azure) |
| `AZURE_STORAGE_CONNECTION_STRING` | Azure connection string | - | Alternative to account+key |
| `AZURE_CONTAINER_NAME` | Azure container name | `pothole-images` | No |
| `DO_SPACE_NAME` | DigitalOcean Space name | - | Yes (if using DO) |
| `DO_REGION` | DigitalOcean region | `nyc3` | No |
| `DO_ACCESS_KEY` | DigitalOcean access key | - | Yes (if using DO) |
| `DO_SECRET_KEY` | DigitalOcean secret key | - | Yes (if using DO) |

## Docker Support

Create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

WORKDIR /app/src

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:create_app()"]
```

Build and run:
```bash
docker build -t pothole-detector-api .
docker run -p 5000:5000 --env-file .env pothole-detector-api
```

## Error Handling

All endpoints return appropriate HTTP status codes:

- `200 OK` - Successful GET/DELETE request
- `201 Created` - Successful POST request
- `400 Bad Request` - Invalid request data
- `500 Internal Server Error` - Server error

Error responses follow this format:
```json
{
  "error": "Error message describing what went wrong"
}
```

## Development

### Running Tests
```bash
# Install test dependencies
pip install pytest pytest-flask

# Run tests (when test suite is created)
pytest
```

### Code Style
```bash
# Install development dependencies
pip install black flake8

# Format code
black src/

# Check code style
flake8 src/
```

## License

MIT
