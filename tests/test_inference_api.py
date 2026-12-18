import io

import pytest
from PIL import Image

from src.inference import api


def test_multipart_parser_extracts_model_and_binary_image():
    boundary = "hydrozero-test-boundary"
    image_bytes = b"\xff\xd8fake-image-payload\x00\xff"
    body = (
        (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="model"\r\n\r\n'
            "cnn_reader\r\n"
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="meter.jpg"\r\n'
            "Content-Type: image/jpeg\r\n\r\n"
        ).encode("ascii")
        + image_bytes
        + f"\r\n--{boundary}--\r\n".encode("ascii")
    )

    fields = api._multipart_fields(f"multipart/form-data; boundary={boundary}", body)

    assert fields["model"] == "cnn_reader"
    assert fields["file"] == (image_bytes, "image/jpeg")


def test_image_validator_accepts_jpeg_and_rejects_invalid_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (16, 8), color="white").save(buffer, format="JPEG")
    api._validate_image(buffer.getvalue(), "image/jpeg")

    with pytest.raises(ValueError, match="not a valid image"):
        api._validate_image(b"not an image", "image/jpeg")


def test_image_validator_rejects_unsupported_media_type():
    with pytest.raises(ValueError, match="JPEG, PNG, or BMP"):
        api._validate_image(b"anything", "application/pdf")


def test_model_is_advertised_only_when_config_and_checkpoint_exist(monkeypatch, tmp_path):
    config_path = tmp_path / "reader.yaml"
    checkpoint_path = tmp_path / "reader.pt"
    monkeypatch.setattr(api, "CONFIG_PATH", config_path)
    monkeypatch.setattr(api, "CHECKPOINT_PATH", checkpoint_path)

    assert api._model_available() is False
    config_path.write_text("model: cnn_multihead\n", encoding="utf-8")
    checkpoint_path.write_bytes(b"checkpoint")
    assert api._model_available() is True
