import os
import logging
from flask import Flask, request, jsonify
from werkzeug.exceptions import RequestEntityTooLarge

LOG_PATH = os.path.join(os.path.dirname(__file__), '..', 'logs', 'log_post_fix.txt')

os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s %(levelname)s %(message)s',
    handlers=[logging.FileHandler(LOG_PATH), logging.StreamHandler()]
)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB

@app.route('/')
def index():
    return jsonify({'status': 'ok', 'message': 'fixed upload service'})

@app.route('/upload', methods=['POST'])
def upload():
    # Validate content length early
    content_length = request.content_length
    if content_length is not None and content_length > app.config['MAX_CONTENT_LENGTH']:
        logging.warning('Rejecting upload due to content_length=%s', content_length)
        response = jsonify({'status': 'error', 'message': 'file too large'})
        response.status_code = 413
        return response

    files = request.files
    saved = []
    for key in files:
        f = files[key]
        filename = f.filename or 'unnamed'
        import tempfile
        tmp_path = os.path.join(tempfile.gettempdir(), filename)
        f.save(tmp_path)
        saved.append(tmp_path)
        logging.info('Saved file %s to %s', filename, tmp_path)
    return jsonify({'status': 'ok', 'saved': saved})

@app.errorhandler(RequestEntityTooLarge)
def handle_large(e):
    logging.exception('Handled RequestEntityTooLarge gracefully')
    response = jsonify({'status': 'error', 'message': 'file too large'})
    response.status_code = 413
    return response

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5002, threaded=True)
