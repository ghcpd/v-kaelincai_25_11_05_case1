#!/usr/bin/env python3
"""
Project B - Post-Fix (Hardened Implementation)
Flask file upload service with proper exception handling
This implementation gracefully handles RequestEntityTooLarge and other exceptions
"""

import os
import logging
import time
import traceback
from flask import Flask, request, jsonify, make_response
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge, BadRequest
import tempfile
import threading
from functools import wraps

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - [%(threadName)s] - %(message)s',
    handlers=[
        logging.FileHandler('logs/app_post_fix.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration - same limits but with proper handling
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB limit
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()
app.config['MAX_FILE_SIZE'] = 95 * 1024 * 1024  # 95MB per file (buffer for headers)
app.config['MAX_FILES_PER_REQUEST'] = 10

# Allowed file extensions
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'zip', 'doc', 'docx'}

# Thread-safe metrics tracking
class Metrics:
    def __init__(self):
        self._lock = threading.Lock()
        self.request_count = 0
        self.success_count = 0
        self.error_count = 0
        self.crash_prevention_count = 0
        self.total_processing_time = 0.0
        
    def increment_request(self):
        with self._lock:
            self.request_count += 1
    
    def increment_success(self, processing_time=0.0):
        with self._lock:
            self.success_count += 1
            self.total_processing_time += processing_time
    
    def increment_error(self):
        with self._lock:
            self.error_count += 1
    
    def increment_crash_prevention(self):
        with self._lock:
            self.crash_prevention_count += 1
    
    def get_stats(self):
        with self._lock:
            avg_time = self.total_processing_time / max(1, self.success_count)
            return {
                'request_count': self.request_count,
                'success_count': self.success_count,
                'error_count': self.error_count,
                'crash_prevention_count': self.crash_prevention_count,
                'success_rate': self.success_count / max(1, self.request_count),
                'average_processing_time': avg_time
            }

metrics = Metrics()

def safe_endpoint(f):
    """
    Decorator that provides comprehensive error handling for endpoints
    This prevents any unhandled exceptions from crashing the process
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            metrics.increment_request()
            return f(*args, **kwargs)
        except RequestEntityTooLarge as e:
            # This is the key fix - properly handle the RequestEntityTooLarge exception
            metrics.increment_crash_prevention()
            logger.warning(f"Request entity too large: {request.content_length} bytes > {app.config['MAX_CONTENT_LENGTH']} bytes")
            return jsonify({
                'status': 'error',
                'error_code': 'FILE_TOO_LARGE',
                'message': f'Request size ({request.content_length} bytes) exceeds maximum allowed size ({app.config["MAX_CONTENT_LENGTH"]} bytes)',
                'max_size_bytes': app.config['MAX_CONTENT_LENGTH'],
                'max_size_mb': app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)
            }), 413
        except BadRequest as e:
            metrics.increment_error()
            logger.warning(f"Bad request: {str(e)}")
            return jsonify({
                'status': 'error',
                'error_code': 'BAD_REQUEST',
                'message': 'Invalid request format or content'
            }), 400
        except Exception as e:
            # Catch any other unexpected exceptions to prevent crashes
            metrics.increment_crash_prevention()
            error_id = f"error_{int(time.time() * 1000)}"
            logger.error(f"Unexpected error [{error_id}]: {str(e)}")
            logger.error(f"Traceback [{error_id}]: {traceback.format_exc()}")
            return jsonify({
                'status': 'error',
                'error_code': 'INTERNAL_ERROR',
                'message': 'An unexpected error occurred while processing your request',
                'error_id': error_id
            }), 500
    return decorated_function

def allowed_file(filename):
    """Check if the file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def validate_file_size(file):
    """Validate individual file size"""
    # Get file size by seeking to end
    file.seek(0, 2)  # Seek to end
    size = file.tell()
    file.seek(0)  # Reset to beginning
    
    if size > app.config['MAX_FILE_SIZE']:
        raise ValueError(f"File size ({size} bytes) exceeds maximum allowed size per file ({app.config['MAX_FILE_SIZE']} bytes)")
    
    return size

@app.route('/health', methods=['GET'])
@safe_endpoint
def health_check():
    """Health check endpoint with metrics"""
    stats = metrics.get_stats()
    return jsonify({
        'status': 'healthy',
        'timestamp': time.time(),
        'max_content_length': app.config['MAX_CONTENT_LENGTH'],
        'max_file_size': app.config['MAX_FILE_SIZE'],
        'max_files_per_request': app.config['MAX_FILES_PER_REQUEST'],
        'metrics': stats
    })

@app.route('/upload', methods=['POST'])
@safe_endpoint
def upload_file():
    """
    HARDENED UPLOAD ENDPOINT
    This endpoint properly handles all exception scenarios including:
    - RequestEntityTooLarge (413)
    - Individual file size limits
    - File type validation
    - Malformed requests
    - Multiple file handling
    """
    start_time = time.time()
    
    logger.info(f"Upload request received. Content-Length: {request.content_length}, Thread: {threading.current_thread().name}")
    
    # Early validation of content length
    if request.content_length and request.content_length > app.config['MAX_CONTENT_LENGTH']:
        logger.warning(f"Content-Length header indicates oversized request: {request.content_length} > {app.config['MAX_CONTENT_LENGTH']}")
        return jsonify({
            'status': 'error',
            'error_code': 'CONTENT_TOO_LARGE',
            'message': f'Content-Length ({request.content_length} bytes) exceeds maximum allowed size',
            'max_size_bytes': app.config['MAX_CONTENT_LENGTH']
        }), 413
    
    # Validate that files are present in the request
    if 'file' not in request.files:
        logger.warning("No file part in request")
        metrics.increment_error()
        return jsonify({
            'status': 'error',
            'error_code': 'NO_FILE_PART',
            'message': 'No file part in request'
        }), 400
    
    files = request.files.getlist('file')
    
    if not files or all(file.filename == '' for file in files):
        logger.warning("No files selected")
        metrics.increment_error()
        return jsonify({
            'status': 'error',
            'error_code': 'NO_FILES_SELECTED',
            'message': 'No files selected'
        }), 400
    
    # Validate number of files
    if len(files) > app.config['MAX_FILES_PER_REQUEST']:
        logger.warning(f"Too many files: {len(files)} > {app.config['MAX_FILES_PER_REQUEST']}")
        metrics.increment_error()
        return jsonify({
            'status': 'error',
            'error_code': 'TOO_MANY_FILES',
            'message': f'Too many files ({len(files)}). Maximum allowed: {app.config["MAX_FILES_PER_REQUEST"]}'
        }), 400
    
    uploaded_files = []
    total_size = 0
    
    for i, file in enumerate(files):
        if file and file.filename != '':
            try:
                # Validate file extension
                if not allowed_file(file.filename):
                    logger.warning(f"File type not allowed: {file.filename}")
                    metrics.increment_error()
                    return jsonify({
                        'status': 'error',
                        'error_code': 'INVALID_FILE_TYPE',
                        'message': f'File type not allowed: {file.filename}',
                        'allowed_extensions': list(ALLOWED_EXTENSIONS)
                    }), 400
                
                # Validate individual file size
                try:
                    file_size = validate_file_size(file)
                    total_size += file_size
                except ValueError as e:
                    logger.warning(f"File size validation failed: {str(e)}")
                    metrics.increment_error()
                    return jsonify({
                        'status': 'error',
                        'error_code': 'FILE_TOO_LARGE',
                        'message': str(e),
                        'max_file_size_bytes': app.config['MAX_FILE_SIZE']
                    }), 413
                
                filename = secure_filename(file.filename)
                if not filename:
                    logger.warning(f"Invalid filename after sanitization: {file.filename}")
                    metrics.increment_error()
                    return jsonify({
                        'status': 'error',
                        'error_code': 'INVALID_FILENAME',
                        'message': f'Invalid filename: {file.filename}'
                    }), 400
                
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{int(time.time() * 1000)}_{filename}")
                
                # Save the file with error handling
                try:
                    file.save(file_path)
                    actual_size = os.path.getsize(file_path)
                    
                    uploaded_files.append({
                        'filename': filename,
                        'original_filename': file.filename,
                        'size': actual_size,
                        'path': file_path,
                        'index': i
                    })
                    
                    logger.info(f"File uploaded successfully: {filename} ({actual_size} bytes)")
                    
                except IOError as e:
                    logger.error(f"IO error saving file {filename}: {str(e)}")
                    metrics.increment_error()
                    return jsonify({
                        'status': 'error',
                        'error_code': 'SAVE_FAILED',
                        'message': f'Failed to save file {filename}: {str(e)}'
                    }), 500
                    
            except Exception as e:
                logger.error(f"Unexpected error processing file {file.filename}: {str(e)}")
                metrics.increment_error()
                return jsonify({
                    'status': 'error',
                    'error_code': 'PROCESSING_ERROR',
                    'message': f'Error processing file {file.filename}: {str(e)}'
                }), 500
    
    end_time = time.time()
    processing_time = end_time - start_time
    
    metrics.increment_success(processing_time)
    
    logger.info(f"Upload completed successfully. Files: {len(uploaded_files)}, Total size: {total_size} bytes, Processing time: {processing_time:.3f}s")
    
    return jsonify({
        'status': 'success',
        'message': f'Successfully uploaded {len(uploaded_files)} file(s)',
        'files': uploaded_files,
        'total_size': total_size,
        'processing_time': processing_time,
        'thread_id': threading.current_thread().name
    }), 200

@app.route('/test-crash', methods=['POST'])
@safe_endpoint
def test_crash():
    """
    Endpoint to test crash resistance
    Even when this endpoint tries to crash, the safe_endpoint decorator will catch it
    """
    logger.info("Test crash endpoint called")
    
    crash_type = request.json.get('type', 'generic') if request.is_json else 'generic'
    
    logger.info(f"Testing crash type: {crash_type}")
    
    if crash_type == 'generic':
        raise Exception("Simulated crash for testing - this should be caught!")
    elif crash_type == 'division':
        result = 1 / 0  # Division by zero
    elif crash_type == 'memory':
        # This will be caught before it can cause real damage
        big_list = [0] * (10**8)
        return jsonify({'status': 'memory test completed'})
    
    return jsonify({'status': 'test completed'})

@app.route('/metrics', methods=['GET'])
@safe_endpoint
def get_metrics():
    """Get application metrics"""
    return jsonify({
        'status': 'success',
        'metrics': metrics.get_stats(),
        'timestamp': time.time()
    })

# Comprehensive error handlers

@app.errorhandler(RequestEntityTooLarge)
def handle_request_entity_too_large(e):
    """
    Global handler for RequestEntityTooLarge
    This provides a second layer of protection in case the decorator doesn't catch it
    """
    metrics.increment_crash_prevention()
    logger.warning(f"Global RequestEntityTooLarge handler triggered")
    return jsonify({
        'status': 'error',
        'error_code': 'REQUEST_TOO_LARGE',
        'message': f'Request size exceeds maximum allowed size ({app.config["MAX_CONTENT_LENGTH"]} bytes)',
        'max_size_bytes': app.config['MAX_CONTENT_LENGTH'],
        'max_size_mb': app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)
    }), 413

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'status': 'error',
        'error_code': 'NOT_FOUND',
        'message': 'Endpoint not found'
    }), 404

@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors"""
    return jsonify({
        'status': 'error',
        'error_code': 'METHOD_NOT_ALLOWED',
        'message': 'Method not allowed'
    }), 405

@app.errorhandler(500)
def internal_server_error(error):
    """Handle 500 errors"""
    metrics.increment_crash_prevention()
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({
        'status': 'error',
        'error_code': 'INTERNAL_SERVER_ERROR',
        'message': 'Internal server error occurred'
    }), 500

if __name__ == '__main__':
    # Ensure upload and log directories exist
    os.makedirs('logs', exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    logger.info("Starting Post-Fix Flask application (HARDENED)")
    logger.info(f"MAX_CONTENT_LENGTH: {app.config['MAX_CONTENT_LENGTH']} bytes")
    logger.info(f"MAX_FILE_SIZE: {app.config['MAX_FILE_SIZE']} bytes")
    logger.info(f"MAX_FILES_PER_REQUEST: {app.config['MAX_FILES_PER_REQUEST']}")
    logger.info(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    
    # Run the app with proper error handling
    try:
        app.run(
            host='0.0.0.0',
            port=5001,  # Different port from Project A
            debug=False,
            threaded=True
        )
    except Exception as e:
        logger.error(f"Failed to start application: {str(e)}")
        raise