#!/usr/bin/env python3
"""
Mock storage service for testing file upload scenarios
This mock simulates external storage dependencies without requiring actual infrastructure
"""

import os
import time
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class MockStorageService:
    """
    Mock storage service that simulates external file storage
    Used to test upload scenarios without requiring real storage infrastructure
    """
    
    def __init__(self, base_path: str = "mock_storage"):
        self.base_path = base_path
        self.files = {}  # In-memory file registry
        self.upload_count = 0
        self.total_size = 0
        
        # Create mock storage directory
        os.makedirs(self.base_path, exist_ok=True)
        logger.info(f"Mock storage initialized at {self.base_path}")
    
    def store_file(self, filename: str, file_data: bytes, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Mock file storage operation
        """
        file_id = f"file_{int(time.time() * 1000)}_{self.upload_count}"
        file_path = os.path.join(self.base_path, file_id)
        
        try:
            # Simulate storage operation
            with open(file_path, 'wb') as f:
                f.write(file_data)
            
            file_info = {
                'file_id': file_id,
                'filename': filename,
                'size': len(file_data),
                'path': file_path,
                'upload_time': time.time(),
                'metadata': metadata or {}
            }
            
            self.files[file_id] = file_info
            self.upload_count += 1
            self.total_size += len(file_data)
            
            logger.info(f"File stored: {filename} -> {file_id} ({len(file_data)} bytes)")
            return file_info
            
        except Exception as e:
            logger.error(f"Failed to store file {filename}: {str(e)}")
            raise
    
    def get_file_info(self, file_id: str) -> Dict[str, Any]:
        """Get information about a stored file"""
        return self.files.get(file_id)
    
    def list_files(self) -> List[Dict[str, Any]]:
        """List all stored files"""
        return list(self.files.values())
    
    def delete_file(self, file_id: str) -> bool:
        """Delete a stored file"""
        if file_id in self.files:
            file_info = self.files[file_id]
            try:
                if os.path.exists(file_info['path']):
                    os.remove(file_info['path'])
                del self.files[file_id]
                self.total_size -= file_info['size']
                logger.info(f"File deleted: {file_id}")
                return True
            except Exception as e:
                logger.error(f"Failed to delete file {file_id}: {str(e)}")
                return False
        return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics"""
        return {
            'total_files': len(self.files),
            'total_size': self.total_size,
            'upload_count': self.upload_count,
            'files': len(self.files)
        }
    
    def cleanup(self):
        """Clean up all stored files"""
        for file_id in list(self.files.keys()):
            self.delete_file(file_id)
        
        try:
            if os.path.exists(self.base_path):
                os.rmdir(self.base_path)
        except OSError:
            pass  # Directory might not be empty
        
        logger.info("Mock storage cleaned up")

# Global mock storage instance
mock_storage = MockStorageService()