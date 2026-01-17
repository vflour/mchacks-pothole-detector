"""
Abstract Storage Backend Interface

This module defines the abstract base class that all storage backends must implement.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


class StorageBackend(ABC):
    """
    Abstract base class for storage backend implementations.
    
    This class defines the interface that all storage backends must implement
    to provide image storage capabilities.
    """
    
    @abstractmethod
    def upload(self, file_data: bytes, filename: str, content_type: str = "image/jpeg") -> Dict[str, Any]:
        """
        Upload file data to the storage backend.
        
        Args:
            file_data: The raw bytes of the file to upload
            filename: The name/key for the file in storage
            content_type: MIME type of the file (default: "image/jpeg")
            
        Returns:
            Dict containing upload metadata (url, filename, etc.)
        """
        pass
    
    @abstractmethod
    def delete(self, filename: str) -> bool:
        """
        Delete a file from the storage backend.
        
        Args:
            filename: The name/key of the file to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        pass
    
    @abstractmethod
    def get_url(self, filename: str) -> str:
        """
        Get the URL for accessing a stored file.
        
        Args:
            filename: The name/key of the file
            
        Returns:
            URL string for accessing the file
        """
        pass
