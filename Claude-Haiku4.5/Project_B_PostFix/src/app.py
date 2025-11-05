"""
Post-fix Flask application with proper exception handling.
Catches werkzeug.exceptions.RequestEntityTooLarge and returns HTTP 413
with graceful error response. Service remains available for other requests.
"""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path

from flask import Flask, request, jsonify
from werkzeug.exceptions import RequestEntityTooLarge, BadRequest

# Configure max upload size to 100MB
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("upload_service.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@app.before_request
def log_request():
    logger.info(f"Incoming request: {request.method} {request.path} from {request.remote_addr}")


@app.route("/health", methods=["GET"])
def health():
    """Simple health check endpoint."""
    return jsonify({"status": "healthy"}), 200


@app.route("/upload", methods=["POST"])
def upload_file():
    """
    File upload endpoint with proper exception handling.
    FIXED: Catches RequestEntityTooLarge and returns HTTP 413 with error details.
    Service continues serving other requests without crashing.
    """
    try:
        if "file" not in request.files:
            logger.warning("Upload request missing 'file' field")
            return jsonify({"error": "No file part"}), 400

        file = request.files["file"]
        if file.filename == "":
            logger.warning("Upload request with empty filename")
            return jsonify({"error": "No selected file"}), 400

        # Simulate file processing
        logger.info(f"Processing uploaded file: {file.filename}")
        filename = Path(UPLOAD_DIR) / file.filename
        file.save(str(filename))
        
        file_size = filename.stat().st_size
        logger.info(f"File saved successfully: {file.filename} ({file_size} bytes)")

        return jsonify({
            "status": "success",
            "message": "File uploaded successfully",
            "filename": file.filename,
            "size": file_size,
        }), 200

    except RequestEntityTooLarge as e:
        # FIXED: Handle oversized payloads gracefully
        logger.warning(
            f"Request entity too large: {request.remote_addr} attempted to upload file exceeding {MAX_CONTENT_LENGTH} bytes"
        )
        return jsonify({
            "status": "error",
            "message": "File too large",
            "details": f"Maximum file size is {MAX_CONTENT_LENGTH / (1024**2):.0f}MB",
            "max_size_bytes": MAX_CONTENT_LENGTH,
        }), 413

    except BadRequest as e:
        logger.warning(f"Bad request in upload: {str(e)}")
        return jsonify({
            "status": "error",
            "message": "Bad request",
            "details": str(e),
        }), 400

    except Exception as e:
        logger.error(f"Unexpected error in upload: {type(e).__name__}: {str(e)}")
        return jsonify({
            "status": "error",
            "message": "Internal server error",
            "details": str(e),
        }), 500


@app.route("/upload_multiple", methods=["POST"])
def upload_multiple():
    """
    Multi-file upload endpoint with exception handling.
    FIXED: Catches oversized payloads and returns HTTP 413.
    """
    try:
        if "files" not in request.files:
            logger.warning("Multi-upload request missing 'files' field")
            return jsonify({"error": "No files part"}), 400

        files = request.files.getlist("files")
        if not files:
            logger.warning("Multi-upload request with empty file list")
            return jsonify({"error": "No selected files"}), 400

        results = []
        for file in files:
            if file and file.filename:
                logger.info(f"Processing file in batch: {file.filename}")
                filename = Path(UPLOAD_DIR) / file.filename
                file.save(str(filename))
                file_size = filename.stat().st_size
                results.append({
                    "filename": file.filename,
                    "size": file_size,
                    "status": "uploaded",
                })

        logger.info(f"Batch upload completed: {len(results)} files processed")
        return jsonify({
            "status": "success",
            "message": f"Uploaded {len(results)} files",
            "files": results,
        }), 200

    except RequestEntityTooLarge as e:
        logger.warning(
            f"Request entity too large in batch upload: {request.remote_addr} attempted to upload batch exceeding {MAX_CONTENT_LENGTH} bytes"
        )
        return jsonify({
            "status": "error",
            "message": "Batch too large",
            "details": f"Maximum batch size is {MAX_CONTENT_LENGTH / (1024**2):.0f}MB",
            "max_size_bytes": MAX_CONTENT_LENGTH,
        }), 413

    except BadRequest as e:
        logger.warning(f"Bad request in batch upload: {str(e)}")
        return jsonify({
            "status": "error",
            "message": "Bad request",
            "details": str(e),
        }), 400

    except Exception as e:
        logger.error(f"Unexpected error in batch upload: {type(e).__name__}: {str(e)}")
        return jsonify({
            "status": "error",
            "message": "Internal server error",
            "details": str(e),
        }), 500


@app.errorhandler(413)
def request_entity_too_large(error):
    """Global handler for RequestEntityTooLarge."""
    logger.warning(f"Global 413 handler triggered: {str(error)}")
    return jsonify({
        "status": "error",
        "message": "Request entity too large",
        "details": "The request body exceeds the maximum allowed size",
        "max_size_bytes": MAX_CONTENT_LENGTH,
    }), 413


@app.errorhandler(404)
def not_found(error):
    logger.warning(f"404 Not Found: {request.path}")
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"500 Internal Server Error: {str(error)}")
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    logger.info("Starting hardened Flask upload service on port 5001")
    app.run(host="0.0.0.0", port=5001, debug=False, use_reloader=False)
