#!/usr/bin/env python3
"""
Enhanced mock storage service for Project B (Post-Fix)
This version includes better error handling and resilience features
"""

import os
import time
import logging
import threading
from typing import List, Dict, Any, Optional
import json
import hashlib

logger = logging.getLogger(__name__)

class EnhancedMockStorageService:
    """
    Enhanced mock storage service with better error handling and metrics
    """
    
    def __init__(self, base_path: str = "enhanced_mock_storage"):
        self.base_path = base_path
        self.files = {}  # In-memory file registry
        self.upload_count = 0
        self.total_size = 0
        self.error_count = 0
        self._lock = threading.Lock()  # Thread safety
        
        # Create mock storage directory
        os.makedirs(self.base_path, exist_ok=True)
        
        # Create metadata directory
        self.metadata_path = os.path.join(self.base_path, "metadata")
        os.makedirs(self.metadata_path, exist_ok=True)
        
        logger.info(f"Enhanced mock storage initialized at {self.base_path}")
    
    def _generate_file_id(self, filename: str) -> str:
        """Generate a unique file ID"""
        timestamp = int(time.time() * 1000)
        hash_input = f"{filename}_{timestamp}_{self.upload_count}"
        file_hash = hashlib.md5(hash_input.encode()).hexdigest()[:8]
        return f"file_{timestamp}_{file_hash}"
    
    def store_file(self, filename: str, file_data: bytes, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Enhanced file storage operation with error handling
        """
        with self._lock:
            try:
                file_id = self._generate_file_id(filename)
                file_path = os.path.join(self.base_path, file_id)
                metadata_file = os.path.join(self.metadata_path, f"{file_id}.json")
                
                # Validate input
                if not filename or not file_data:
                    raise ValueError("Invalid filename or file data")
                
                if len(file_data) > 200 * 1024 * 1024:  # 200MB limit for mock
                    raise ValueError(f"File too large for mock storage: {len(file_data)} bytes")
                
                # Store file data
                with open(file_path, 'wb') as f:
                    f.write(file_data)
                
                # Create file metadata
                file_info = {
                    'file_id': file_id,
                    'filename': filename,
                    'size': len(file_data),
                    'path': file_path,
                    'upload_time': time.time(),
                    'checksum': hashlib.sha256(file_data).hexdigest(),
                    'metadata': metadata or {},
                    'thread_id': threading.current_thread().name
                }
                
                # Store metadata
                with open(metadata_file, 'w') as f:
                    json.dump(file_info, f, indent=2)
                
                self.files[file_id] = file_info
                self.upload_count += 1
                self.total_size += len(file_data)
                
                logger.info(f"File stored successfully: {filename} -> {file_id} ({len(file_data)} bytes)")
                return file_info
                
            except Exception as e:
                self.error_count += 1
                logger.error(f"Failed to store file {filename}: {str(e)}")
                raise
    
    def get_file_info(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a stored file"""
        with self._lock:
            return self.files.get(file_id)
    
    def list_files(self) -> List[Dict[str, Any]]:
        """List all stored files"""
        with self._lock:
            return list(self.files.values())
    
    def delete_file(self, file_id: str) -> bool:
        """Delete a stored file"""
        with self._lock:
            if file_id in self.files:
                file_info = self.files[file_id]
                try:
                    # Delete file
                    if os.path.exists(file_info['path']):
                        os.remove(file_info['path'])
                    
                    # Delete metadata
                    metadata_file = os.path.join(self.metadata_path, f"{file_id}.json")
                    if os.path.exists(metadata_file):
                        os.remove(metadata_file)
                    
                    del self.files[file_id]
                    self.total_size -= file_info['size']
                    logger.info(f"File deleted: {file_id}")
                    return True
                    
                except Exception as e:
                    self.error_count += 1
                    logger.error(f"Failed to delete file {file_id}: {str(e)}")
                    return False
            return False
    
    def verify_file(self, file_id: str) -> Dict[str, Any]:
        """Verify file integrity"""
        with self._lock:
            if file_id not in self.files:
                return {'valid': False, 'error': 'File not found'}
            
            file_info = self.files[file_id]
            
            try:
                # Check if file exists
                if not os.path.exists(file_info['path']):
                    return {'valid': False, 'error': 'File missing from storage'}
                
                # Verify checksum
                with open(file_info['path'], 'rb') as f:
                    actual_checksum = hashlib.sha256(f.read()).hexdigest()
                
                if actual_checksum != file_info['checksum']:
                    return {'valid': False, 'error': 'Checksum mismatch'}
                
                return {'valid': True, 'checksum': actual_checksum}
                
            except Exception as e:
                return {'valid': False, 'error': str(e)}
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive storage statistics"""
        with self._lock:
            return {
                'total_files': len(self.files),
                'total_size': self.total_size,
                'upload_count': self.upload_count,
                'error_count': self.error_count,
                'active_files': len(self.files),
                'storage_efficiency': len(self.files) / max(1, self.upload_count),
                'average_file_size': self.total_size / max(1, len(self.files))
            }
    
    def cleanup(self):
        """Clean up all stored files"""
        with self._lock:
            file_ids = list(self.files.keys())
            for file_id in file_ids:
                self.delete_file(file_id)
            
            # Clean up directories
            try:
                if os.path.exists(self.metadata_path):
                    os.rmdir(self.metadata_path)
                if os.path.exists(self.base_path):
                    os.rmdir(self.base_path)
            except OSError as e:
                logger.warning(f"Could not remove storage directories: {str(e)}")
            
            logger.info("Enhanced mock storage cleaned up")
    
    def health_check(self) -> Dict[str, Any]:
        """Perform a health check on the storage service"""
        try:
            # Check if base directory is accessible
            test_file = os.path.join(self.base_path, "health_check_test")
            with open(test_file, 'w') as f:
                f.write("health check")
            os.remove(test_file)
            
            return {
                'healthy': True,
                'base_path_accessible': True,
                'stats': self.get_stats()
            }
        except Exception as e:
            return {
                'healthy': False,
                'error': str(e),
                'stats': self.get_stats()
            }

# Global enhanced mock storage instance
enhanced_mock_storage = EnhancedMockStorageService()