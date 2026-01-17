"""
Image Storage Package

A flexible Python package for storing base64-encoded images using various cloud storage backends.
"""

from .storage_backend import StorageBackend
from .digitalocean_backend import DigitalOceanS3Backend
from .azure_backend import AzureBlobBackend
from .image_storage import ImageStorageModule

__all__ = [
    'StorageBackend',
    'DigitalOceanS3Backend',
    'AzureBlobBackend',
    'ImageStorageModule',
]

__version__ = '1.0.0'
