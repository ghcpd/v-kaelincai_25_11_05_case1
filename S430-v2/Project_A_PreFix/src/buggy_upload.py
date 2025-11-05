import os
import time
import logging
from flask import Flask, request, jsonify

# Vulnerable app: doesn't gracefully handle oversized uploads
# Instead of returning 413 or catching the exception, it will crash
# intentionally via os._exit for demonstration.

app = Flask(__name__)
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s', filename=os.path.join(os.path.dirname(__file__), '..', 'logs', 'pre_fix.log'))
logger = logging.getLogger('buggy_upload')

@app.route('/')
def index():
    return jsonify({'status': 'ok', 'message': 'pre-fix vulnerable upload service running'})

@app.route('/upload', methods=['POST'])
def upload():
    # naive behavior: check header and simulate crash when too large
    content_length = request.content_length or 0

    # This simulates a bug: instead of raising an HTTP 413, the app crashes
    # to mimic a worker dying on oversized input
    if content_length and content_length > MAX_CONTENT_LENGTH:
        logger.error('Received oversized upload (%d bytes) - simulating worker crash', content_length)
        # Crash process to simulate unhandled exception bringing down the worker
        os._exit(1)

    # read file(s) -- this reads into memory and could be slow
    files = request.files.getlist('file')
    if not files:
        # Could be a malformed payload
        data = request.get_data(force=True, as_text=False)
        logger.info('Non-file payload received, size=%d', len(data))
        return jsonify({'status': 'ok', 'message': 'received raw data', 'size': len(data)})

    sizes = []
    for f in files:
        content = f.read()
        sizes.append(len(content))
    logger.info('Received files sizes=%s', sizes)
    return jsonify({'status': 'ok', 'sizes': sizes})

if __name__ == '__main__':
    # Run the dev server; tests will run against this
    print('Starting pre-fix vulnerable server on port 5001')
    app.run(host='127.0.0.1', port=5001, threaded=True)
