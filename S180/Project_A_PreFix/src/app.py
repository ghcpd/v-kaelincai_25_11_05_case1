import os
import logging
from flask import Flask, request, jsonify

app = Flask(__name__)
# 100 MiB limit
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024

logging.basicConfig(filename='../logs/log_pre_fix.txt', level=logging.INFO,
                    format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger('prefix')

@app.route('/upload', methods=['POST'])
def upload():
    # Intentionally vulnerable: on oversized payload we simulate a crash by exiting process
    # This demonstrates a crash-prone behavior
    content_length = request.content_length or 0
    logger.info(f"Received upload, content_length={content_length}")
    # If request's Content-Length is larger than configured MAX_CONTENT_LENGTH, simulate crash
    if content_length > app.config['MAX_CONTENT_LENGTH']:
        logger.error('Payload too large -> simulating worker crash!')
        # Simulate crash by killing the process (uncaught in app)
        os._exit(1)

    f = request.files.get('file')
    if not f:
        return jsonify({'status': 'error', 'message': 'no file provided'}), 400

    data = f.read()  # may use lots of memory but fine for small test
    logger.info(f"Saved file {f.filename}, size={len(data)}")
    return jsonify({'status': 'ok', 'size': len(data)}), 201

if __name__ == '__main__':
    # ensure logs dir exists
    os.makedirs('../logs', exist_ok=True)
    app.run(host='127.0.0.1', port=5001, debug=False)
