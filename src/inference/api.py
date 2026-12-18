"""Small HTTP API for the validated local HydroZero CNN checkpoint.

Run from the repository root with ``python -m src.inference.api``. The service
uses only the Python standard library for HTTP and follows the mobile client's
``/health``, ``/models``, and multipart ``/predict`` contract.
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import os
import threading
import time
from email.message import Message
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, UnidentifiedImageError

ROOT = Path(__file__).resolve().parents[2]
MODEL_ID = "cnn_multihead_strong_aspect_40ep"
MODEL_NAME = "CNN multi-head (ResNet18, 40 epochs)"
CONFIG_PATH = ROOT / "configs" / f"{MODEL_ID}.yaml"
CHECKPOINT_PATH = ROOT / "models" / f"{MODEL_ID}.pt"
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000

_PIPELINE = None
_PIPELINE_LOCK = threading.RLock()
_LOG = logging.getLogger("hydrozero.api")


def _model_available() -> bool:
    return CONFIG_PATH.is_file() and CHECKPOINT_PATH.is_file()


def _multipart_fields(content_type: str, body: bytes) -> dict[str, str | tuple[bytes, str]]:
    """Decode a bounded multipart body into text fields and one file payload."""
    header = Message()
    header["content-type"] = content_type
    if header.get_content_type() != "multipart/form-data" or not header.get_boundary():
        raise ValueError("Expected multipart/form-data with a boundary.")
    message = BytesParser(policy=default).parsebytes(
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("ascii") + body
    )
    if not message.is_multipart():
        raise ValueError("Malformed multipart request.")

    fields: dict[str, str | tuple[bytes, str]] = {}
    for part in message.iter_parts():
        if part.get_content_disposition() != "form-data":
            continue
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        payload = part.get_payload(decode=True) or b""
        if part.get_filename() is not None:
            fields[name] = (payload, part.get_content_type())
        else:
            charset = part.get_content_charset() or "utf-8"
            fields[name] = payload.decode(charset, errors="replace")
    return fields


def _validate_image(data: bytes, content_type: str) -> None:
    if content_type not in {"image/jpeg", "image/png", "image/bmp", "application/octet-stream"}:
        raise ValueError("Use a JPEG, PNG, or BMP image.")
    if not data:
        raise ValueError("The uploaded image is empty.")
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in {"JPEG", "PNG", "BMP"}:
                raise ValueError("Use a JPEG, PNG, or BMP image.")
            width, height = image.size
            if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                raise ValueError("The image dimensions exceed the supported limit.")
            image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("The uploaded file is not a valid image.") from error


def _get_pipeline():
    """Load the frozen checkpoint once and serialize access to its model."""
    global _PIPELINE
    with _PIPELINE_LOCK:
        if _PIPELINE is None:
            if not _model_available():
                raise FileNotFoundError("The validated CNN checkpoint or config is missing.")
            from src.inference.pipeline import MeterReadingPipeline

            _PIPELINE = MeterReadingPipeline.from_config(CONFIG_PATH, weights=CHECKPOINT_PATH)
        return _PIPELINE


class HydroZeroAPIHandler(BaseHTTPRequestHandler):
    """HTTP routes shared by the website adapter and the mobile app."""

    server_version = "HydroZero/0.1"

    def _send_json(self, status: int, payload: dict[str, object]) -> None:
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path == "/health":
            if not _model_available():
                self._send_json(503, {"status": "unavailable"})
                return
            try:
                _get_pipeline()
            except Exception:
                _LOG.exception("The inference model could not be loaded during health check")
                self._send_json(503, {"status": "unavailable"})
                return
            self._send_json(200, {"status": "ok"})
        elif path == "/models":
            models = [{"id": MODEL_ID, "name": MODEL_NAME}] if _model_available() else []
            self._send_json(200, {"models": models})
        else:
            self._send_json(404, {"detail": "Route not found."})

    def do_POST(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
        if urlsplit(self.path).path.rstrip("/") != "/predict":
            self._send_json(404, {"detail": "Route not found."})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"detail": "Invalid Content-Length header."})
            return
        if content_length <= 0:
            self._send_json(400, {"detail": "The request body is empty."})
            return
        if content_length > MAX_UPLOAD_BYTES + 64 * 1024:
            self._send_json(413, {"detail": "The upload exceeds the 20 MiB limit."})
            return

        body = self.rfile.read(content_length)
        try:
            fields = _multipart_fields(self.headers.get("Content-Type", ""), body)
        except (ValueError, UnicodeError):
            self._send_json(400, {"detail": "Malformed multipart request."})
            return
        model = fields.get("model")
        uploaded = fields.get("file")
        if not isinstance(model, str) or not model:
            self._send_json(422, {"detail": "A model identifier is required."})
            return
        if not isinstance(uploaded, tuple):
            self._send_json(422, {"detail": "An image file is required."})
            return
        if model != MODEL_ID:
            self._send_json(404, {"detail": "The requested model is not available."})
            return
        image_bytes, content_type = uploaded
        if len(image_bytes) > MAX_UPLOAD_BYTES:
            self._send_json(413, {"detail": "The upload exceeds the 20 MiB limit."})
            return
        try:
            _validate_image(image_bytes, content_type)
        except ValueError as error:
            self._send_json(415, {"detail": str(error)})
            return

        started = time.perf_counter()
        try:
            with _PIPELINE_LOCK:
                reading = _get_pipeline().read(image_bytes)
        except FileNotFoundError:
            self._send_json(503, {"detail": "The trained model is not installed."})
            return
        except Exception:
            _LOG.exception("Inference failed for model %s", model)
            self._send_json(500, {"detail": "Inference failed. Please retry the request."})
            return

        self._send_json(
            200,
            {
                "text": reading.text,
                "confidence": reading.confidence,
                "digit_confidences": reading.digit_confidences,
                "duration_ms": round((time.perf_counter() - started) * 1000),
            },
        )


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the development API server until interrupted."""
    server = ThreadingHTTPServer((host, port), HydroZeroAPIHandler)
    server.daemon_threads = True
    print(f"HydroZero API listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping HydroZero API.")
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=os.environ.get("HYDROZERO_API_HOST", "127.0.0.1"))
    parser.add_argument(
        "--port", type=int, default=int(os.environ.get("HYDROZERO_API_PORT", "8000"))
    )
    args = parser.parse_args()
    serve(args.host, args.port)


if __name__ == "__main__":
    main()
