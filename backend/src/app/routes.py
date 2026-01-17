"""
API Routes

This module defines the API endpoints for the pothole detector application.
"""

import base64
import os
from flask import Blueprint, request, jsonify
from werkzeug.exceptions import BadRequest

from .db.image_storage import ImageStorageModule
from .db.azure_backend import AzureBlobBackend
from .db.digitalocean_backend import DigitalOceanS3Backend


# Create blueprint
api_bp = Blueprint('api', __name__)


def get_storage_backend():
    """
    Initialize and return the appropriate storage backend based on environment.
    
    Returns:
        ImageStorageModule instance configured with the selected backend
    """
    provider = os.getenv('STORAGE_PROVIDER', 'azure').lower()
    
    if provider == 'azure':
        backend = AzureBlobBackend(
            account_name=os.getenv('AZURE_STORAGE_ACCOUNT'),
            account_key=os.getenv('AZURE_STORAGE_KEY'),
            connection_string=os.getenv('AZURE_STORAGE_CONNECTION_STRING'),
            container_name=os.getenv('AZURE_CONTAINER_NAME', 'pothole-images'),
            create_container=True
        )
    elif provider == 'digitalocean':
        backend = DigitalOceanS3Backend(
            space_name=os.getenv('DO_SPACE_NAME'),
            region=os.getenv('DO_REGION', 'nyc3'),
            access_key=os.getenv('DO_ACCESS_KEY'),
            secret_key=os.getenv('DO_SECRET_KEY')
        )
    else:
        raise ValueError(f"Unknown storage provider: {provider}")
    
    return ImageStorageModule(
        storage_backend=backend,
        folder_prefix=os.getenv('STORAGE_FOLDER_PREFIX', 'pothole-images')
    )


@api_bp.route('/upload', methods=['POST'])
def upload_image():
    """
    Upload a base64 encoded image.
    
    Expected JSON payload:
    {
        "image": "base64-encoded-image-string",
        "content_type": "image/jpeg",  # optional, defaults to image/jpeg
        "filename": "custom-name.jpg"   # optional, auto-generated if not provided
    }
    
    Returns:
        JSON response with upload metadata
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        if 'image' not in data:
            return jsonify({'error': 'Missing "image" field in request'}), 400
        
        base64_image = data['image']
        content_type = data.get('content_type', 'image/jpeg')
        filename = data.get('filename')
        
        # Get storage backend
        storage = get_storage_backend()
        
        # Store the image
        result = storage.store_image(
            base64_string=base64_image,
            filename=filename,
            content_type=content_type
        )
        
        return jsonify({
            'success': True,
            'message': 'Image uploaded successfully',
            'data': result
        }), 201
        
    except ValueError as e:
        return jsonify({'error': f'Invalid image data: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@api_bp.route('/images/<path:filename>', methods=['GET'])
def get_image_url(filename):
    """
    Get the URL for a stored image.
    
    Args:
        filename: The filename/path of the image
        
    Returns:
        JSON response with the image URL
    """
    try:
        storage = get_storage_backend()
        url = storage.get_image_url(filename)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'url': url
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Failed to get image URL: {str(e)}'}), 500


@api_bp.route('/images/<path:filename>', methods=['DELETE'])
def delete_image(filename):
    """
    Delete a stored image.
    
    Args:
        filename: The filename/path of the image to delete
        
    Returns:
        JSON response indicating success or failure
    """
    try:
        storage = get_storage_backend()
        success = storage.delete_image(filename)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Image {filename} deleted successfully'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to delete image'
            }), 500
            
    except Exception as e:
        return jsonify({'error': f'Delete failed: {str(e)}'}), 500


@api_bp.route('/test', methods=['GET'])
def test_endpoint():
    """
    Test endpoint to verify API is working.
    
    Returns:
        JSON response with test message
    """
    return jsonify({
        'success': True,
        'message': 'API is working!',
        'storage_provider': os.getenv('STORAGE_PROVIDER', 'azure')
    }), 200
