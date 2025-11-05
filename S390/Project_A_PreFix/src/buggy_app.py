import os
import logging
from flask import Flask, request, jsonify
from werkzeug.exceptions import RequestEntityTooLarge

LOG_PATH = os.path.join(os.path.dirname(__file__), '..', 'logs', 'log_pre_fix.txt')

# Ensure log directory exists
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s %(levelname)s %(message)s',
    handlers=[logging.FileHandler(LOG_PATH), logging.StreamHandler()]
)

app = Flask(__name__)
# Vulnerable configuration: 100MB limit
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB

@app.route('/')
def index():
    return jsonify({'status': 'ok', 'message': 'buggy upload service'})

@app.route('/upload', methods=['POST'])
def upload():
    # naive handling: save uploaded file(s) to /tmp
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

# Vulnerable error handler: crash the process upon RequestEntityTooLarge
@app.errorhandler(RequestEntityTooLarge)
def handle_large(e):
    logging.exception('RequestEntityTooLarge encountered - simulating process crash')
    # Simulate an unclean crash: kill the process
    os._exit(1)

if __name__ == '__main__':
    # When run directly, start Flask dev server
    app.run(host='127.0.0.1', port=5001, threaded=True)
