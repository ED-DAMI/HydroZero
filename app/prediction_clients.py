"""Prediction adapters used by the HydroZero front end.

The mock adapter deliberately returns an unmistakable sample reading. Keeping it
behind the same small interface as local inference lets the UI exercise its
review flow before the team's HTTP API contract is agreed.
"""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.request
import uuid
from typing import Any, Protocol

import numpy as np
from PIL import Image

from src.models.base import BaseReader, Reading


class PredictionClient(Protocol):
    """Common front-end interface for mock and local prediction providers."""

    def predict(self, image: Any) -> Reading:
        """Return the proposed five-digit meter reading for an RGB image."""


class MockPredictionClient:
    """Return a fixed, explicitly fictitious reading for UI demonstrations."""

    def predict(self, image: Any) -> Reading:
        array = np.asarray(image)
        if array.ndim != 3 or array.shape[-1] != 3 or array.size == 0:
            raise ValueError("The mock prediction client expects a non-empty RGB image.")
        return Reading("00427", [0.91, 0.88, 0.92, 0.86, 0.58], 0.58)


class LocalPredictionClient:
    """Adapt the existing model pipeline to the front-end prediction interface."""

    def __init__(self, reader: BaseReader) -> None:
        self.reader = reader

    def predict(self, image: Any) -> Reading:
        from src.inference.pipeline import MeterReadingPipeline

        return MeterReadingPipeline(reader=self.reader).read(image)


class HTTPPredictionClient:
    """Send a cropped RGB display to the shared HydroZero HTTP API."""

    def __init__(self, base_url: str, model_id: str, timeout: float = 60.0) -> None:
        normalized_url = base_url.strip().rstrip("/")
        if not normalized_url.startswith(("http://", "https://")):
            raise ValueError("The inference API URL must start with http:// or https://.")
        self.base_url = normalized_url
        self.model_id = model_id
        self.timeout = timeout

    @staticmethod
    def _encode_jpeg(image: Any) -> bytes:
        array = np.asarray(image)
        if array.ndim == 2:
            array = np.repeat(array[:, :, None], 3, axis=2)
        if array.ndim != 3 or array.shape[-1] not in (3, 4) or array.size == 0:
            raise ValueError("The inference API expects a non-empty RGB image.")
        array = array[:, :, :3]
        if array.dtype != np.uint8:
            if np.issubdtype(array.dtype, np.floating) and array.size and array.max() <= 1.0:
                array = array * 255.0
            array = np.clip(array, 0, 255).astype(np.uint8)
        buffer = io.BytesIO()
        Image.fromarray(np.ascontiguousarray(array)).save(buffer, format="JPEG", quality=95)
        return buffer.getvalue()

    def predict(self, image: Any) -> Reading:
        jpeg = self._encode_jpeg(image)
        boundary = f"hydrozero-{uuid.uuid4().hex}"
        body = (
            (
                f"--{boundary}\r\n"
                'Content-Disposition: form-data; name="model"\r\n\r\n'
                f"{self.model_id}\r\n"
            ).encode()
            + (
                f"--{boundary}\r\n"
                'Content-Disposition: form-data; name="file"; filename="meter.jpg"\r\n'
                "Content-Type: image/jpeg\r\n\r\n"
            ).encode("ascii")
            + jpeg
            + f"\r\n--{boundary}--\r\n".encode("ascii")
        )
        request = urllib.request.Request(
            f"{self.base_url}/predict",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = response.read()
        except urllib.error.HTTPError as error:
            try:
                detail = json.loads(error.read().decode("utf-8")).get("detail", "Request failed")
            except (UnicodeError, json.JSONDecodeError, AttributeError):
                detail = "Request failed"
            raise RuntimeError(f"Inference API returned HTTP {error.code}: {detail}") from error
        except urllib.error.URLError as error:
            raise RuntimeError(f"Could not reach the inference API: {error.reason}") from error

        try:
            result = json.loads(payload.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise ValueError("The inference API returned invalid JSON.") from error
        if not isinstance(result, dict):
            raise ValueError("The inference API returned an invalid response.")
        text = result.get("text")
        confidence = result.get("confidence")
        digit_confidences = result.get("digit_confidences")
        duration_ms = result.get("duration_ms")
        if (
            not isinstance(text, str)
            or not isinstance(confidence, (int, float))
            or isinstance(confidence, bool)
            or not 0.0 <= confidence <= 1.0
            or not isinstance(duration_ms, (int, float))
            or isinstance(duration_ms, bool)
            or duration_ms < 0
            or not isinstance(digit_confidences, list)
            or len(digit_confidences) != 5
            or any(
                not isinstance(score, (int, float))
                or isinstance(score, bool)
                or not 0.0 <= score <= 1.0
                for score in digit_confidences
            )
        ):
            raise ValueError("The inference API returned an invalid prediction contract.")
        return Reading(text, [float(score) for score in digit_confidences], float(confidence))
