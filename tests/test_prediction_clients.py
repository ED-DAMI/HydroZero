"""Tests for front-end prediction providers."""

import numpy as np
import pytest

from app.prediction_clients import HTTPPredictionClient, MockPredictionClient


def test_mock_prediction_is_a_five_digit_reading_with_leading_zeros():
    reading = MockPredictionClient().predict(np.zeros((32, 64, 3), dtype=np.uint8))

    assert reading.text == "00427"
    assert len(reading.digit_confidences) == 5
    assert reading.confidence == pytest.approx(0.58)


@pytest.mark.parametrize(
    "image",
    [np.zeros((0, 64, 3), dtype=np.uint8), np.zeros((32, 64), dtype=np.uint8)],
)
def test_mock_prediction_rejects_empty_or_non_rgb_images(image):
    with pytest.raises(ValueError, match="non-empty RGB image"):
        MockPredictionClient().predict(image)


def test_http_prediction_client_sends_multipart_and_preserves_leading_zeros(monkeypatch):
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return (
                b'{"text":"00029","confidence":0.9,'
                b'"digit_confidences":[0.95,0.93,0.92,0.89,0.8],"duration_ms":10}'
            )

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["body"] = request.data
        captured["content_type"] = request.get_header("Content-type")
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("app.prediction_clients.urllib.request.urlopen", fake_urlopen)
    client = HTTPPredictionClient("http://127.0.0.1:8000/", "cnn_reader")
    reading = client.predict(np.zeros((60, 200, 3), dtype=np.uint8))

    assert captured["url"] == "http://127.0.0.1:8000/predict"
    assert captured["content_type"].startswith("multipart/form-data; boundary=")
    assert b'name="model"' in captured["body"]
    assert b"cnn_reader" in captured["body"]
    assert b'name="file"; filename="meter.jpg"' in captured["body"]
    assert b"\xff\xd8" in captured["body"]
    assert captured["timeout"] == 60.0
    assert reading.text == "00029"
    assert reading.confidence == pytest.approx(0.9)
    assert len(reading.digit_confidences) == 5


def test_http_prediction_client_rejects_invalid_api_contract(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"text":"029","confidence":1.2,"digit_confidences":[]}'

    monkeypatch.setattr(
        "app.prediction_clients.urllib.request.urlopen", lambda *_args, **_kwargs: FakeResponse()
    )
    client = HTTPPredictionClient("http://127.0.0.1:8000", "cnn_reader")

    with pytest.raises(ValueError, match="invalid prediction contract"):
        client.predict(np.zeros((60, 200, 3), dtype=np.uint8))
