import os
import logging
from flask import Flask, request, jsonify
from werkzeug.exceptions import RequestEntityTooLarge

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024

logging.basicConfig(filename='../logs/log_post_fix.txt', level=logging.INFO,
                    format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger('postfix')

@app.errorhandler(RequestEntityTooLarge)
def handle_too_large(e):
    logger.warning(f"RequestEntityTooLarge detected: {e}")
    return jsonify({'status': 'error', 'message': 'file too large'}), 413

@app.route('/upload', methods=['POST'])
def upload():
    content_length = request.content_length or 0
    logger.info(f"Received upload, content_length={content_length}")
    if content_length > app.config['MAX_CONTENT_LENGTH']:
        logger.info('Rejecting oversized payload gracefully')
        return jsonify({'status': 'error', 'message': 'file too large'}), 413

    f = request.files.get('file')
    if not f:
        return jsonify({'status': 'error', 'message': 'no file provided'}), 400

    data = f.read()
    logger.info(f"Saved file {f.filename}, size={len(data)}")
    return jsonify({'status': 'ok', 'size': len(data)}), 201

if __name__ == '__main__':
    os.makedirs('../logs', exist_ok=True)
    app.run(host='127.0.0.1', port=5002, debug=False)
