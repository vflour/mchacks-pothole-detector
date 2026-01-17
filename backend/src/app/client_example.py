"""
Example client script to test the Flask API.

This script demonstrates how to interact with the pothole detector API.
"""

import requests
import base64
import json
from pathlib import Path


# API Base URL
API_URL = "http://localhost:5000"


def test_health_check():
    """Test the health check endpoint."""
    print("Testing health check...")
    try:
        response = requests.get(f"{API_URL}/health")
        if response.status_code == 200:
            print("✓ Server is healthy")
            print(f"  Response: {response.json()}")
        else:
            print(f"✗ Health check failed: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to server. Is it running?")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False
    return True


def test_api_info():
    """Test the root API endpoint."""
    print("\nTesting API info...")
    try:
        response = requests.get(f"{API_URL}/")
        if response.status_code == 200:
            data = response.json()
            print("✓ API info retrieved")
            print(f"  Version: {data.get('version')}")
            print(f"  Endpoints: {list(data.get('endpoints', {}).keys())}")
        else:
            print(f"✗ API info failed: {response.status_code}")
    except Exception as e:
        print(f"✗ Error: {e}")


def test_api_endpoint():
    """Test the test endpoint."""
    print("\nTesting API test endpoint...")
    try:
        response = requests.get(f"{API_URL}/api/test")
        if response.status_code == 200:
            data = response.json()
            print("✓ API test endpoint working")
            print(f"  Storage Provider: {data.get('storage_provider')}")
        else:
            print(f"✗ Test endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"✗ Error: {e}")


def upload_sample_image():
    """Upload a sample image (1x1 red pixel JPEG)."""
    print("\nTesting image upload...")
    
    # Tiny 1x1 red pixel JPEG (base64 encoded)
    tiny_jpeg_base64 = (
        "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0a"
        "HBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIy"
        "MjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAABAAEDASIA"
        "AhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAv/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEB"
        "AQAAAAAAAAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwCwAA8A/9k="
    )
    
    payload = {
        "image": f"data:image/jpeg;base64,{tiny_jpeg_base64}",
        "content_type": "image/jpeg"
    }
    
    try:
        response = requests.post(
            f"{API_URL}/api/upload",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 201:
            data = response.json()
            print("✓ Image uploaded successfully")
            print(f"  URL: {data['data']['url']}")
            print(f"  Filename: {data['data']['filename']}")
            print(f"  Size: {data['data']['size']} bytes")
            return data['data']['filename']
        else:
            print(f"✗ Upload failed: {response.status_code}")
            print(f"  Response: {response.text}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    return None


def get_image_url(filename):
    """Get the URL for an uploaded image."""
    if not filename:
        print("\nSkipping get_image_url test (no filename)")
        return
    
    print(f"\nGetting URL for {filename}...")
    try:
        response = requests.get(f"{API_URL}/api/images/{filename}")
        if response.status_code == 200:
            data = response.json()
            print("✓ Image URL retrieved")
            print(f"  URL: {data['url']}")
        else:
            print(f"✗ Get URL failed: {response.status_code}")
    except Exception as e:
        print(f"✗ Error: {e}")


def delete_image(filename):
    """Delete an uploaded image."""
    if not filename:
        print("\nSkipping delete_image test (no filename)")
        return
    
    print(f"\nDeleting {filename}...")
    try:
        response = requests.delete(f"{API_URL}/api/images/{filename}")
        if response.status_code == 200:
            data = response.json()
            print("✓ Image deleted successfully")
        else:
            print(f"✗ Delete failed: {response.status_code}")
    except Exception as e:
        print(f"✗ Error: {e}")


def upload_custom_image(image_path):
    """Upload a custom image file."""
    print(f"\nUploading custom image: {image_path}")
    
    path = Path(image_path)
    if not path.exists():
        print(f"✗ File not found: {image_path}")
        return None
    
    try:
        # Read and encode the image
        with open(path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')
        
        # Determine content type from extension
        content_type_map = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.webp': 'image/webp'
        }
        content_type = content_type_map.get(path.suffix.lower(), 'image/jpeg')
        
        payload = {
            "image": f"data:{content_type};base64,{image_data}",
            "content_type": content_type,
            "filename": path.name
        }
        
        response = requests.post(
            f"{API_URL}/api/upload",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 201:
            data = response.json()
            print("✓ Custom image uploaded successfully")
            print(f"  URL: {data['data']['url']}")
            print(f"  Filename: {data['data']['filename']}")
            print(f"  Size: {data['data']['size']} bytes")
            return data['data']['filename']
        else:
            print(f"✗ Upload failed: {response.status_code}")
            print(f"  Response: {response.text}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    return None


def main():
    """Run all tests."""
    print("=" * 60)
    print("Pothole Detector API Client Test")
    print("=" * 60)
    
    # Test health check first
    if not test_health_check():
        print("\n⚠️  Server is not running. Start it with:")
        print("  cd backend/src && python run.py")
        return
    
    # Test API info
    test_api_info()
    
    # Test API test endpoint
    test_api_endpoint()
    
    # Test image upload
    filename = upload_sample_image()
    
    # Test getting image URL
    get_image_url(filename)
    
    # Test deleting image
    delete_image(filename)
    
    print("\n" + "=" * 60)
    print("All tests completed!")
    print("=" * 60)
    print("\nTo upload your own image:")
    print("  python client_example.py /path/to/your/image.jpg")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        # Upload custom image if path provided
        custom_image = sys.argv[1]
        print("=" * 60)
        print("Custom Image Upload")
        print("=" * 60)
        test_health_check()
        upload_custom_image(custom_image)
    else:
        # Run all tests
        main()
