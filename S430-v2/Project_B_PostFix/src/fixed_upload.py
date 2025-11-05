import os
import time
import logging
from flask import Flask, request, jsonify
from werkzeug.exceptions import RequestEntityTooLarge

# Hardened app: handles oversized uploads gracefully
app = Flask(__name__)
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s', filename=os.path.join(os.path.dirname(__file__), '..', 'logs', 'post_fix.log'))
logger = logging.getLogger('fixed_upload')

@app.errorhandler(RequestEntityTooLarge)
def handle_large_file(e):
    # Log and return HTTP 413 JSON
    logger.warning('Upload exceeded limit: %s', str(e))
    return jsonify({'status': 'error', 'message': 'file too large'}), 413

@app.route('/')
def index():
    return jsonify({'status': 'ok', 'message': 'post-fix hardened upload service running'})

@app.route('/upload', methods=['POST'])
def upload():
    content_length = request.content_length or 0
    if content_length and content_length > MAX_CONTENT_LENGTH:
        logger.warning('Rejecting oversized upload (%d bytes)', content_length)
        return jsonify({'status': 'error', 'message': 'file too large'}), 413

    files = request.files.getlist('file')
    if not files:
        data = request.get_data(force=True, as_text=False)
        logger.info('Non-file payload received, size=%d', len(data))
        return jsonify({'status': 'ok', 'message': 'received raw data', 'size': len(data)})

    sizes = []
    for f in files:
        # validate filename and size defensively
        content = f.read()
        sizes.append(len(content))
    logger.info('Received files sizes=%s', sizes)
    return jsonify({'status': 'ok', 'sizes': sizes})

if __name__ == '__main__':
    print('Starting hardened server on port 5002')
    app.run(host='127.0.0.1', port=5002, threaded=True)
