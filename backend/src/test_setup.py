"""
Simple test script to verify the Flask server setup.

This script tests the API endpoints without requiring actual cloud storage.
"""

import sys
import os

# Add parent directory to path to import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_app_creation():
    """Test that the Flask app can be created."""
    print("Testing app creation...")
    try:
        from app import create_app
        app = create_app()
        print("✓ Flask app created successfully")
        return app
    except Exception as e:
        print(f"✗ Failed to create app: {e}")
        return None


def test_routes(app):
    """Test that routes are registered."""
    print("\nTesting routes registration...")
    if not app:
        print("✗ No app available for testing")
        return
    
    with app.test_client() as client:
        # Test health endpoint
        try:
            response = client.get('/health')
            if response.status_code == 200:
                print("✓ Health endpoint working")
                print(f"  Response: {response.get_json()}")
            else:
                print(f"✗ Health endpoint failed: {response.status_code}")
        except Exception as e:
            print(f"✗ Health endpoint error: {e}")
        
        # Test root endpoint
        try:
            response = client.get('/')
            if response.status_code == 200:
                print("✓ Root endpoint working")
                data = response.get_json()
                print(f"  API Version: {data.get('version')}")
            else:
                print(f"✗ Root endpoint failed: {response.status_code}")
        except Exception as e:
            print(f"✗ Root endpoint error: {e}")
        
        # Test API test endpoint
        try:
            response = client.get('/api/test')
            if response.status_code == 200:
                print("✓ API test endpoint working")
                print(f"  Response: {response.get_json()}")
            else:
                print(f"✗ API test endpoint failed: {response.status_code}")
        except Exception as e:
            print(f"✗ API test endpoint error: {e}")


def check_dependencies():
    """Check if required dependencies are installed."""
    print("\nChecking dependencies...")
    dependencies = {
        'flask': 'Flask',
        'flask_cors': 'Flask-CORS',
    }
    
    all_installed = True
    for module, name in dependencies.items():
        try:
            __import__(module)
            print(f"✓ {name} installed")
        except ImportError:
            print(f"✗ {name} not installed")
            all_installed = False
    
    if not all_installed:
        print("\nInstall missing dependencies with:")
        print("  pip install -r ../requirements.txt")
    
    return all_installed


def main():
    """Run all tests."""
    print("=" * 50)
    print("Flask Server Setup Test")
    print("=" * 50)
    
    # Check dependencies
    deps_ok = check_dependencies()
    if not deps_ok:
        print("\n⚠️  Some dependencies are missing. Install them first.")
        return
    
    # Test app creation
    app = test_app_creation()
    
    # Test routes
    test_routes(app)
    
    print("\n" + "=" * 50)
    print("Test completed!")
    print("=" * 50)
    print("\nTo start the server, run:")
    print("  python run.py")
    print("\nOr with proper environment:")
    print("  export STORAGE_PROVIDER=azure")
    print("  python run.py")


if __name__ == '__main__':
    main()
