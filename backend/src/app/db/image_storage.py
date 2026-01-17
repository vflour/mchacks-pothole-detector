"""
Image Storage Module

This module provides the main ImageStorageModule class for handling
base64 encoded images and storing them using various storage backends.
"""

import base64
import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from .storage_backend import StorageBackend


class ImageStorageModule:
    """
    Main module for handling image storage operations.
    
    This class takes base64 encoded images and stores them using
    a configurable storage backend.
    """
    
    def __init__(self, storage_backend: StorageBackend, folder_prefix: str = "images"):
        """
        Initialize the image storage module.
        
        Args:
            storage_backend: An instance of a StorageBackend implementation
            folder_prefix: Optional prefix/folder for organizing images (default: "images")
        """
        self.storage_backend = storage_backend
        self.folder_prefix = folder_prefix
    
    def store_image(
        self,
        base64_string: str,
        filename: Optional[str] = None,
        content_type: str = "image/jpeg"
    ) -> Dict[str, Any]:
        """
        Store a base64 encoded image.
        
        Args:
            base64_string: Base64 encoded image string (with or without data URI prefix)
            filename: Optional custom filename (default: auto-generated UUID)
            content_type: MIME type of the image (default: "image/jpeg")
            
        Returns:
            Dict containing storage metadata (url, filename, etc.)
            
        Raises:
            ValueError: If base64 string is invalid
        """
        # Remove data URI prefix if present (e.g., "data:image/jpeg;base64,")
        if ',' in base64_string and base64_string.startswith('data:'):
            base64_string = base64_string.split(',', 1)[1]
        
        # Decode base64 string to bytes
        try:
            image_data = base64.b64decode(base64_string)
        except Exception as e:
            raise ValueError(f"Invalid base64 string: {e}")
        
        # Generate filename if not provided
        if filename is None:
            # Extract extension from content_type
            extension = content_type.split('/')[-1]
            if extension == 'jpeg':
                extension = 'jpg'
            
            # Generate unique filename with timestamp and UUID
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            unique_id = str(uuid.uuid4())[:8]
            filename = f"{timestamp}_{unique_id}.{extension}"
        
        # Add folder prefix
        full_filename = f"{self.folder_prefix}/{filename}" if self.folder_prefix else filename
        
        # Upload to storage backend
        result = self.storage_backend.upload(image_data, full_filename, content_type)
        
        return result
    
    def delete_image(self, filename: str) -> bool:
        """
        Delete an image from storage.
        
        Args:
            filename: The filename/key of the image to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        # Add folder prefix if not already present
        if self.folder_prefix and not filename.startswith(self.folder_prefix):
            full_filename = f"{self.folder_prefix}/{filename}"
        else:
            full_filename = filename
        
        return self.storage_backend.delete(full_filename)
    
    def get_image_url(self, filename: str) -> str:
        """
        Get the URL for accessing a stored image.
        
        Args:
            filename: The filename/key of the image
            
        Returns:
            URL string for accessing the image
        """
        # Add folder prefix if not already present
        if self.folder_prefix and not filename.startswith(self.folder_prefix):
            full_filename = f"{self.folder_prefix}/{filename}"
        else:
            full_filename = filename
        
        return self.storage_backend.get_url(full_filename)
