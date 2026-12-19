import cv2
import numpy as np
from fastapi.testclient import TestClient

from app import api
from src.models.base import Reading

client = TestClient(api.app)


def _encoded_image() -> bytes:
    success, encoded = cv2.imencode(".jpg", np.zeros((32, 64, 3), dtype=np.uint8))
    assert success
    return encoded.tobytes()


def test_health_and_models_match_mobile_contract():
    assert client.get("/health").json() == {"status": "ok"}

    response = client.get("/models")

    assert response.status_code == 200
    models = response.json()["models"]
    assert {"id": "crnn_ctc_meilleur", "name": "CRNN CTC (meilleur)"} in models
    assert {"id": "crnn_ctc_56", "name": "CRNN CTC 56"} in models


def test_predict_accepts_mobile_multipart_and_returns_metadata(monkeypatch):
    seen_model_ids = []

    class FakePipeline:
        def read(self, image):
            assert image.shape == (32, 64, 3)
            return Reading("00123", [0.8] * 5, 0.8)

    def fake_pipeline_for(model_id):
        seen_model_ids.append(model_id)
        return FakePipeline()

    monkeypatch.setattr(api, "_pipeline_for", fake_pipeline_for)
    response = client.post(
        "/predict",
        data={"model": "crnn_ctc_56"},
        files={"file": ("meter.jpg", _encoded_image(), "image/jpeg")},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["text"] == "00123"
    assert result["confidence"] == 0.8
    assert result["duration_ms"] >= 0
    assert seen_model_ids == ["crnn_ctc_56"]


def test_predict_rejects_empty_or_non_image_uploads():
    empty_response = client.post(
        "/predict",
        data={"model": "crnn_ctc_meilleur"},
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    invalid_type_response = client.post(
        "/predict",
        data={"model": "crnn_ctc_meilleur"},
        files={"file": ("file.txt", b"not an image", "text/plain")},
    )

    assert empty_response.status_code == 400
    assert invalid_type_response.status_code == 415
