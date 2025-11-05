#!/usr/bin/env python3
"""
Project A - Pre-Fix (Vulnerable Implementation)
Flask file upload service with unhandled RequestEntityTooLarge exception
This implementation will crash when files larger than MAX_CONTENT_LENGTH are uploaded
"""

import os
import logging
import time
from flask import Flask, request, jsonify, make_response
from werkzeug.utils import secure_filename
import tempfile

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app_pre_fix.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration - this is where the vulnerability lies
# MAX_CONTENT_LENGTH limits the entire request size
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB limit
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()

# Allowed file extensions
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'zip', 'doc', 'docx'}

def allowed_file(filename):
    """Check if the file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': time.time(),
        'max_content_length': app.config['MAX_CONTENT_LENGTH']
    })

@app.route('/upload', methods=['POST'])
def upload_file():
    """
    VULNERABLE UPLOAD ENDPOINT
    This endpoint does NOT handle werkzeug.exceptions.RequestEntityTooLarge
    When a file larger than MAX_CONTENT_LENGTH is uploaded, Flask/Werkzeug
    raises RequestEntityTooLarge which is not caught, causing the process to crash
    """
    start_time = time.time()
    
    logger.info(f"Upload request received. Content-Length: {request.content_length}")
    
    # Note: This code will never be reached if the request exceeds MAX_CONTENT_LENGTH
    # because Werkzeug will raise RequestEntityTooLarge before the view function is called
    
    if 'file' not in request.files:
        logger.warning("No file part in request")
        return jsonify({
            'status': 'error',
            'message': 'No file part in request'
        }), 400
    
    files = request.files.getlist('file')
    
    if not files or all(file.filename == '' for file in files):
        logger.warning("No files selected")
        return jsonify({
            'status': 'error',
            'message': 'No files selected'
        }), 400
    
    uploaded_files = []
    
    for file in files:
        if file and file.filename != '':
            if allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                
                try:
                    file.save(file_path)
                    file_size = os.path.getsize(file_path)
                    
                    uploaded_files.append({
                        'filename': filename,
                        'size': file_size,
                        'path': file_path
                    })
                    
                    logger.info(f"File uploaded successfully: {filename} ({file_size} bytes)")
                    
                except Exception as e:
                    logger.error(f"Error saving file {filename}: {str(e)}")
                    return jsonify({
                        'status': 'error',
                        'message': f'Error saving file: {str(e)}'
                    }), 500
            else:
                logger.warning(f"File type not allowed: {file.filename}")
                return jsonify({
                    'status': 'error',
                    'message': f'File type not allowed: {file.filename}'
                }), 400
    
    end_time = time.time()
    processing_time = end_time - start_time
    
    logger.info(f"Upload completed successfully. Processing time: {processing_time:.3f}s")
    
    return jsonify({
        'status': 'success',
        'message': f'Successfully uploaded {len(uploaded_files)} file(s)',
        'files': uploaded_files,
        'processing_time': processing_time
    }), 200

@app.route('/test-crash', methods=['POST'])
def test_crash():
    """
    Endpoint to simulate a crash scenario for testing
    This endpoint intentionally raises an unhandled exception
    """
    logger.info("Test crash endpoint called")
    
    crash_type = request.json.get('type', 'generic') if request.is_json else 'generic'
    
    if crash_type == 'generic':
        raise Exception("Simulated crash for testing")
    elif crash_type == 'division':
        result = 1 / 0  # Division by zero
    elif crash_type == 'memory':
        # This won't actually crash in most cases due to Python's memory management
        # but demonstrates the concept
        big_list = [0] * (10**8)
        return jsonify({'status': 'memory test completed'})
    
    return jsonify({'status': 'test completed'})

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'status': 'error',
        'message': 'Endpoint not found'
    }), 404

@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors"""
    return jsonify({
        'status': 'error',
        'message': 'Method not allowed'
    }), 405

# Note: Deliberately NOT handling RequestEntityTooLarge (413) error
# This is the vulnerability - when a request exceeds MAX_CONTENT_LENGTH,
# Werkzeug raises RequestEntityTooLarge and the application crashes

if __name__ == '__main__':
    # Ensure upload and log directories exist
    os.makedirs('logs', exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    logger.info("Starting Pre-Fix Flask application (VULNERABLE)")
    logger.info(f"MAX_CONTENT_LENGTH: {app.config['MAX_CONTENT_LENGTH']} bytes")
    logger.info(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    
    # Run the app
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=False,  # Disable debug mode to better simulate production crashes
        threaded=True  # Enable threading to handle concurrent requests
    )
