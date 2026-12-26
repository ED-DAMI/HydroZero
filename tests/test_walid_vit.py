from pathlib import Path

import pytest
import torch

from src.models.vit_multihead_walid import (
    ViTMultiTetes,
    WalidViTReader,
    decode_walid_logits,
)


def _logits(characters: str) -> torch.Tensor:
    mapping = "0123456789_"
    values = torch.full((1, 6, 11), -20.0)
    for position, character in enumerate(characters):
        values[0, position, mapping.index(character)] = 20.0
    return values


def test_notebook_decoder_preserves_leading_zero_and_empty_sixth_position():
    prediction = decode_walid_logits(_logits("00029_"))

    assert prediction.text == "00029"
    assert prediction.raw_characters == "00029_"
    assert prediction.class_indices == [0, 0, 0, 2, 9, 10]
    assert len(prediction.position_scores) == 6
    assert prediction.confidence == pytest.approx(sum(prediction.position_scores) / 6)


def test_notebook_decoder_keeps_valid_six_digit_reading_intact():
    prediction = decode_walid_logits(_logits("123456"))

    assert prediction.text == "123456"
    assert prediction.raw_characters == "123456"


def test_notebook_decoder_rejects_internal_empty_class():
    with pytest.raises(ValueError, match="Unsupported decoded"):
        decode_walid_logits(_logits("_12345"))


def test_exact_architecture_has_six_independent_eleven_class_heads():
    model = ViTMultiTetes()
    assert len(model.tetes) == 6
    assert all(head.in_features == 384 and head.out_features == 11 for head in model.tetes)
    with torch.inference_mode():
        assert tuple(model(torch.zeros(1, 3, 64, 224)).shape) == (1, 6, 11)


def test_final_checkpoint_loads_strictly():
    checkpoint = Path("models/vit_multihead_5_6_s42_meilleur.pt")
    if not checkpoint.is_file():
        pytest.skip("Walid checkpoint artifact is not installed in this checkout.")
    reader = WalidViTReader(checkpoint)
    with torch.inference_mode():
        output = reader.model(torch.zeros(1, 3, 64, 224))
    assert tuple(output.shape) == (1, 6, 11)
