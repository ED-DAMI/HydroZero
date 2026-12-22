"""Checkpoint inventory and mechanical transition unit tests."""

import yaml

from app.ui.lab_models import discover_models
from app.ui.wheel_lab import _increment


def test_model_discovery_requires_same_stem_config_and_real_checkpoint(tmp_path):
    config_dir, model_dir = tmp_path / "configs", tmp_path / "models"
    config_dir.mkdir()
    model_dir.mkdir()
    (config_dir / "cnn_multihead_strong_aspect_40ep.yaml").write_text(
        yaml.safe_dump(
            {
                "data": {"image_size": [48, 160]},
                "model": {"name": "cnn_multihead", "backbone": "resnet18"},
            }
        ),
        encoding="utf-8",
    )
    checkpoint = model_dir / "cnn_multihead_strong_aspect_40ep.pt"
    checkpoint.write_bytes(b"test-only checkpoint fixture")
    (model_dir / "cnn_multihead_strong.pt").write_bytes(b"unpaired file")

    available, unavailable = discover_models(config_dir=config_dir, model_dir=model_dir)

    assert [entry.model_id for entry in available] == ["cnn_multihead_strong_aspect_40ep"]
    assert available[0].image_size == (48, 160)
    assert available[0].checkpoint_size == checkpoint.stat().st_size
    assert len(available[0].checkpoint_sha256) == 64
    assert any("matching config is missing" in entry for entry in unavailable)


def test_mechanical_wheel_increment_preserves_five_characters_and_carry():
    assert _increment("00009", 5) == "00010"
    assert _increment("00999", 5) == "01000"
    assert _increment("99999", 5) == "00000"
    assert _increment("00123", 4) == "00133"
