import cv2
import numpy as np
import yaml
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
    by_id = {item["id"]: item for item in models}
    assert set(by_id) == {
        "cnn_multihead_strong_aspect_40ep",
        "crnn_ctc_meilleur",
        "crnn_ctc_56",
        "wheel_cnn",
        "vit_multihead_5_6_s42",
    }
    assert by_id["crnn_ctc_meilleur"]["name"] == "CRNN CTC (meilleur)"
    assert by_id["crnn_ctc_56"]["name"] == "CRNN CTC 56"
    assert by_id["cnn_multihead_strong_aspect_40ep"]["name"] == (
        "CNN Multi-head ResNet18 (V4)"
    )
    assert by_id["wheel_cnn"]["name"] == "Wheel CNN"
    assert by_id["vit_multihead_5_6_s42"]["output_lengths"] == [5, 6]
    assert by_id["vit_multihead_5_6_s42"]["capabilities"] == [
        "five_digit", "six_digit", "raw_six_position_scores"
    ]
    assert all("not a probability of correctness" in item["score_semantics"] for item in models)


def test_predict_accepts_mobile_multipart_and_returns_metadata(monkeypatch):
    seen_model_ids = []
    seen_optimize_flags = []

    class FakePipeline:
        def read(self, image, *, optimize_v4=False):
            seen_optimize_flags.append(optimize_v4)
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
    assert result["model_id"] == "crnn_ctc_56"
    assert result["model_name"] == "CRNN CTC 56"
    assert result["digit_confidences"] == [0.8] * 5
    assert "not a probability of correctness" in result["score_semantics"]
    assert result["inference_mode"] == "model_native"
    assert seen_model_ids == ["crnn_ctc_56"]
    assert seen_optimize_flags == [False]


def test_v4_predict_reports_horizontal_translation_tta(monkeypatch):
    seen_optimize_flags = []

    class FakePipeline:
        def read(self, image, *, optimize_v4=False):
            seen_optimize_flags.append(optimize_v4)
            return Reading("00123", [0.8] * 5, 0.8)

    monkeypatch.setattr(api, "_pipeline_for", lambda _model_id: FakePipeline())
    response = client.post(
        "/predict",
        data={"model": "cnn_multihead_strong_aspect_40ep"},
        files={"file": ("meter.jpg", _encoded_image(), "image/jpeg")},
    )

    assert response.status_code == 200
    assert response.json()["text"] == "00123"
    assert response.json()["inference_mode"] == "v4_horizontal_translation_tta_pm1px_mean_logits"
    assert seen_optimize_flags == [True]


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


def test_predict_rejects_unknown_model_id():
    response = client.post(
        "/predict",
        data={"model": "unregistered_model"},
        files={"file": ("meter.jpg", _encoded_image(), "image/jpeg")},
    )

    assert response.status_code == 404


def test_catalog_withholds_v4_with_missing_or_mismatched_checkpoint(tmp_path, monkeypatch):
    config_dir = tmp_path / "configs"
    models_dir = tmp_path / "models"
    config_dir.mkdir()
    models_dir.mkdir()
    config = {
        "model": {"name": "cnn_multihead"},
        "data": {"image_size": [48, 160]},
    }
    (config_dir / "cnn_multihead_strong_aspect_40ep.yaml").write_text(
        yaml.safe_dump(config), encoding="utf-8"
    )
    monkeypatch.setattr(api, "ROOT", tmp_path)
    model_id = "cnn_multihead_strong_aspect_40ep"

    assert model_id not in api._model_catalog()

    checkpoint_path = models_dir / "cnn_multihead_strong_aspect_40ep.pt"
    checkpoint_path.write_bytes(b"not the frozen V4 checkpoint")
    assert model_id not in api._model_catalog()


def test_predict_rejects_decoded_images_over_pixel_limit(monkeypatch):
    class OversizedDecodedImage:
        shape = (5000, 5000, 3)

    monkeypatch.setattr(api.cv2, "imdecode", lambda *_args: OversizedDecodedImage())
    response = client.post(
        "/predict",
        data={"model": "crnn_ctc_56"},
        files={"file": ("meter.jpg", _encoded_image(), "image/jpeg")},
    )

    assert response.status_code == 413



def test_walid_predict_preserves_six_digit_output_and_metadata(monkeypatch):
    class FakePrediction:
        text = "123456"
        confidence = 0.75
        position_scores = [0.8, 0.7, 0.75, 0.7, 0.8, 0.75]

        def as_metadata(self):
            return {
                "reading_length": 6,
                "raw_characters": "123456",
                "class_indices": [1, 2, 3, 4, 5, 6],
                "class_mapping": "0123456789_",
                "class_probabilities": [[0.0] * 11 for _ in range(6)],
                "logits": [[0.0] * 11 for _ in range(6)],
            }

    class FakeReader:
        def predict_details(self, _image):
            return FakePrediction()

    monkeypatch.setattr(api, "_walid_reader_for", lambda _model_id: FakeReader())
    response = client.post(
        "/predict",
        data={"model": "vit_multihead_5_6_s42"},
        files={"file": ("meter.jpg", _encoded_image(), "image/jpeg")},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["text"] == "123456"
    assert result["confidence"] == 0.75
    assert len(result["digit_confidences"]) == 6
    assert result["model_output"]["raw_characters"] == "123456"
    assert len(result["model_output"]["logits"]) == 6
