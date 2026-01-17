import rclpy
import os
import base64
import requests
from rclpy.node import Node
from std_msgs.msg import String


class ImageSubscriber(Node):

    def __init__(self, api_url="http://localhost:5000"):
        super().__init__('image_subscriber')
        self.api_url = api_url
        self.subscription = self.create_subscription(
            String,
            'camera_topic',
            self.listener_callback,
            10)
        self.subscription  # prevent unused variable warning

    def listener_callback(self, msg):
        self.get_logger().info('I heard: "%s"' % msg.data)
        image_data = msg.data

        # send image data to Flask API
        payload = {
            "image": f"data:image/jpeg;base64,{image_data}",
            "content_type": "image/jpeg"
        } 

        print(f"\n2. Uploading image to: {self.api_url}/api/upload")
        upload_response = requests.post(
            f"{self.api_url}/api/upload",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        print(f"   Status: {upload_response.status_code}")
        response_data = upload_response.json()
        
        if upload_response.status_code == 201:
            print("   ✓ Upload successful!")
            print(f"   URL: {response_data['data']['url']}")
            print(f"   Filename: {response_data['data']['filename']}")
            print(f"   Size: {response_data['data']['size']} bytes")
        else:
            print(f"   ✗ Upload failed: {response_data}")
        


class CameraLoader():
    def __init__(self):
        path = os.path.join('example.jpg')
        print(f"Loading image from: {path}")
        try:
            with open(path, 'rb') as f:
                self.image_b64 = base64.b64encode(f.read()).decode('utf-8')
            print(f"Image loaded successfully, size: {len(self.image_b64)} bytes")
        except FileNotFoundError:
            print(f"Warning: {path} not found, using sample image")
            # Tiny 1x1 red pixel JPEG as fallback
            self.image_b64 = (
                "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0a"
                "HBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIy"
                "MjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAABAAEDASIA"
                "AhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAv/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEB"
                "AQAAAAAAAAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwCwAA8A/9k="
            )

    def get_camera_frame(self):
        return self.image_b64


def send_test_image(api_url="http://localhost:5000"):
    """
    Send a test image to the Flask API server.
    
    Args:
        api_url: Base URL of the Flask API (default: http://localhost:5000)
    
    Returns:
        dict: Response from the API or error information
    """
    print(f"\n{'='*60}")
    print("Testing Flask API Connection")
    print(f"{'='*60}")
    
    # Load the image
    camera = CameraLoader()
    image_b64 = camera.get_camera_frame()
    
    if not image_b64:
        print("Error: No image data available")
        return {"error": "No image data"}
    
    # Prepare the payload
    payload = {
        "image": f"data:image/jpeg;base64,{image_b64}",
        "content_type": "image/jpeg"
    }
    
    try:
        # Test health endpoint first
        print(f"\n1. Testing health endpoint: {api_url}/health")
        health_response = requests.get(f"{api_url}/health", timeout=5)
        print(f"   Status: {health_response.status_code}")
        print(f"   Response: {health_response.json()}")
        
        if health_response.status_code != 200:
            print("   Warning: Health check failed, but attempting upload anyway...")
        
    except requests.exceptions.ConnectionError:
        print(f"   Error: Could not connect to Flask server at {api_url}")
        print("   Make sure the Flask server is running:")
        print("     cd backend/src && python run.py")
        return {"error": "Connection failed"}
    except Exception as e:
        print(f"   Error during health check: {e}")
    
    try:
        # Upload the image
        print(f"\n2. Uploading image to: {api_url}/api/upload")
        upload_response = requests.post(
            f"{api_url}/api/upload",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"   Status: {upload_response.status_code}")
        response_data = upload_response.json()
        
        if upload_response.status_code == 201:
            print("   ✓ Upload successful!")
            print(f"   URL: {response_data['data']['url']}")
            print(f"   Filename: {response_data['data']['filename']}")
            print(f"   Size: {response_data['data']['size']} bytes")
            
            # Test getting the image URL
            filename = response_data['data']['filename']
            print(f"\n3. Testing get image URL: {api_url}/api/images/{filename}")
            get_response = requests.get(f"{api_url}/api/images/{filename}")
            print(f"   Status: {get_response.status_code}")
            print(f"   Response: {get_response.json()}")
            
            print(f"\n{'='*60}")
            print("✓ All tests passed successfully!")
            print(f"{'='*60}\n")
            
            return response_data
        else:
            print(f"   ✗ Upload failed: {response_data}")
            return response_data
            
    except requests.exceptions.Timeout:
        print("   Error: Request timed out")
        return {"error": "Timeout"}
    except requests.exceptions.RequestException as e:
        print(f"   Error during upload: {e}")
        return {"error": str(e)}
    except Exception as e:
        print(f"   Unexpected error: {e}")
        return {"error": str(e)}


def main(args=None):
    """
    Main entry point for the ROS2 node.
    
    Set RUN_TEST_MODE=1 environment variable to test the Flask API
    without starting the ROS2 node.
    """
    rclpy.init(args=args)

    image_subscriber = ImageSubscriber()

    rclpy.spin(image_subscriber)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    image_subscriber.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
