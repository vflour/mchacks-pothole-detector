"""
DigitalOcean Spaces Storage Backend

This module provides a storage backend implementation for DigitalOcean Spaces,
which is S3-compatible object storage.
"""

import io
from typing import Optional, Dict, Any

from .storage_backend import StorageBackend


class DigitalOceanS3Backend(StorageBackend):
    """
    DigitalOcean Spaces storage backend implementation.
    
    DigitalOcean Spaces is S3-compatible object storage.
    """
    
    def __init__(
        self,
        space_name: str,
        region: str,
        access_key: str,
        secret_key: str,
        endpoint_url: Optional[str] = None,
        public_url: Optional[str] = None
    ):
        """
        Initialize DigitalOcean Spaces backend.
        
        Args:
            space_name: Name of the DigitalOcean Space (bucket)
            region: Region code (e.g., 'nyc3', 'sfo3')
            access_key: DigitalOcean Spaces access key
            secret_key: DigitalOcean Spaces secret key
            endpoint_url: Optional custom endpoint URL (default: constructed from region)
            public_url: Optional custom public URL (default: constructed from space name and region)
        """
        try:
            import boto3
            from botocore.client import Config
        except ImportError:
            raise ImportError(
                "boto3 is required for DigitalOcean S3 backend. "
                "Install it with: pip install boto3"
            )
        
        self.space_name = space_name
        self.region = region
        
        # Construct endpoint URL if not provided
        if endpoint_url is None:
            endpoint_url = f"https://{region}.digitaloceanspaces.com"
        
        # Construct public URL if not provided
        if public_url is None:
            self.public_url = f"https://{space_name}.{region}.digitaloceanspaces.com"
        else:
            self.public_url = public_url
        
        # Initialize S3 client
        self.s3_client = boto3.client(
            's3',
            region_name=region,
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(signature_version='s3v4')
        )
    
    def upload(self, file_data: bytes, filename: str, content_type: str = "image/jpeg") -> Dict[str, Any]:
        """
        Upload file data to DigitalOcean Spaces.
        
        Args:
            file_data: The raw bytes of the file to upload
            filename: The name/key for the file in the Space
            content_type: MIME type of the file (default: "image/jpeg")
            
        Returns:
            Dict containing upload metadata including:
                - url: Public URL of the uploaded file
                - filename: The filename/key used in storage
                - size: Size of the uploaded file in bytes
                - content_type: MIME type of the file
        """
        file_obj = io.BytesIO(file_data)
        
        # Upload to DigitalOcean Spaces
        self.s3_client.upload_fileobj(
            file_obj,
            self.space_name,
            filename,
            ExtraArgs={
                'ContentType': content_type,
                'ACL': 'public-read'  # Make publicly accessible
            }
        )
        
        url = self.get_url(filename)
        
        return {
            'url': url,
            'filename': filename,
            'size': len(file_data),
            'content_type': content_type
        }
    
    def delete(self, filename: str) -> bool:
        """
        Delete a file from DigitalOcean Spaces.
        
        Args:
            filename: The name/key of the file to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        try:
            self.s3_client.delete_object(
                Bucket=self.space_name,
                Key=filename
            )
            return True
        except Exception as e:
            print(f"Error deleting file {filename}: {e}")
            return False
    
    def get_url(self, filename: str) -> str:
        """
        Get the public URL for accessing a stored file.
        
        Args:
            filename: The name/key of the file
            
        Returns:
            Public URL string for accessing the file
        """
        return f"{self.public_url}/{filename}"
