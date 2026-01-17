"""
Azure Blob Storage Backend

This module provides a storage backend implementation for Azure Blob Storage.
"""

from typing import Optional, Dict, Any

from .storage_backend import StorageBackend


class AzureBlobBackend(StorageBackend):
    """
    Azure Blob Storage backend implementation.
    
    Azure Blob Storage is Microsoft's object storage solution for the cloud.
    """
    
    def __init__(
        self,
        account_name: str,
        account_key: Optional[str] = None,
        connection_string: Optional[str] = None,
        container_name: str = "images",
        create_container: bool = True
    ):
        """
        Initialize Azure Blob Storage backend.
        
        Args:
            account_name: Azure Storage account name
            account_key: Azure Storage account key (optional if using connection_string)
            connection_string: Full Azure Storage connection string (optional if using account_name + account_key)
            container_name: Name of the blob container (default: "images")
            create_container: Whether to create the container if it doesn't exist (default: True)
            
        Note:
            Provide either (account_name + account_key) OR connection_string.
            Connection string format: 
            "DefaultEndpointsProtocol=https;AccountName=<name>;AccountKey=<key>;EndpointSuffix=core.windows.net"
        """
        try:
            from azure.storage.blob import BlobServiceClient, ContentSettings, PublicAccess
        except ImportError:
            raise ImportError(
                "azure-storage-blob is required for Azure Blob Storage backend. "
                "Install it with: pip install azure-storage-blob"
            )
        
        self.account_name = account_name
        self.container_name = container_name
        
        # Initialize BlobServiceClient
        if connection_string:
            self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        elif account_name and account_key:
            account_url = f"https://{account_name}.blob.core.windows.net"
            self.blob_service_client = BlobServiceClient(account_url=account_url, credential=account_key)
        else:
            raise ValueError("Must provide either connection_string or (account_name + account_key)")
        
        # Get container client
        self.container_client = self.blob_service_client.get_container_client(container_name)
        
        # Create container if it doesn't exist and create_container is True
        if create_container:
            try:
                if not self.container_client.exists():
                    # Create container with public blob access
                    self.container_client.create_container(public_access=PublicAccess.Blob)
            except Exception as e:
                print(f"Warning: Could not create/verify container: {e}")
        
        # Store ContentSettings class for later use
        self._ContentSettings = ContentSettings
    
    def upload(self, file_data: bytes, filename: str, content_type: str = "image/jpeg") -> Dict[str, Any]:
        """
        Upload file data to Azure Blob Storage.
        
        Args:
            file_data: The raw bytes of the file to upload
            filename: The name/key for the blob
            content_type: MIME type of the file (default: "image/jpeg")
            
        Returns:
            Dict containing upload metadata including:
                - url: Public URL of the uploaded blob
                - filename: The blob name used in storage
                - size: Size of the uploaded file in bytes
                - content_type: MIME type of the file
        """
        # Get blob client for this file
        blob_client = self.container_client.get_blob_client(filename)
        
        # Set content settings
        content_settings = self._ContentSettings(content_type=content_type)
        
        # Upload the blob
        blob_client.upload_blob(
            file_data,
            overwrite=True,
            content_settings=content_settings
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
        Delete a blob from Azure Blob Storage.
        
        Args:
            filename: The name/key of the blob to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        try:
            blob_client = self.container_client.get_blob_client(filename)
            blob_client.delete_blob()
            return True
        except Exception as e:
            print(f"Error deleting blob {filename}: {e}")
            return False
    
    def get_url(self, filename: str) -> str:
        """
        Get the public URL for accessing a stored blob.
        
        Args:
            filename: The name/key of the blob
            
        Returns:
            Public URL string for accessing the blob
        """
        blob_client = self.container_client.get_blob_client(filename)
        return blob_client.url
    
    def generate_sas_url(self, filename: str, expiry_hours: int = 24) -> str:
        """
        Generate a Shared Access Signature (SAS) URL for temporary access.
        
        Useful for private containers where you want to grant temporary access.
        
        Args:
            filename: The name/key of the blob
            expiry_hours: Number of hours until the SAS URL expires (default: 24)
            
        Returns:
            SAS URL string with temporary access token
        """
        try:
            from azure.storage.blob import generate_blob_sas, BlobSasPermissions
            from datetime import datetime, timedelta
            
            blob_client = self.container_client.get_blob_client(filename)
            
            # Generate SAS token
            sas_token = generate_blob_sas(
                account_name=self.account_name,
                container_name=self.container_name,
                blob_name=filename,
                account_key=self.blob_service_client.credential.account_key,
                permission=BlobSasPermissions(read=True),
                expiry=datetime.utcnow() + timedelta(hours=expiry_hours)
            )
            
            return f"{blob_client.url}?{sas_token}"
        except Exception as e:
            print(f"Error generating SAS URL: {e}")
            return self.get_url(filename)
