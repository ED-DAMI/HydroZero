"""Smoke checks for Israe's published frozen CNN checkpoint."""

from __future__ import annotations

import hashlib
from pathlib import Path

import torch
import yaml

from src.inference.pipeline import MeterReadingPipeline

ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT = ROOT / "models" / "cnn_multihead_strong_aspect_40ep.pt"
CONFIG = ROOT / "configs" / "cnn_multihead_strong_aspect_40ep.yaml"
EXPECTED_SHA256 = "875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222"


def test_frozen_checkpoint_loads_offline_and_returns_five_digit_heads() -> None:
    assert CHECKPOINT.is_file()
    assert CHECKPOINT.stat().st_size == 44_897_987
    assert hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest() == EXPECTED_SHA256

    options = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert options["data"]["image_size"] == [48, 160]
    pipeline = MeterReadingPipeline.from_config(options, weights=CHECKPOINT)
    reader = pipeline.reader.to("cpu").eval()
    with torch.inference_mode():
        logits = reader(torch.zeros(1, 3, 48, 160))

    assert tuple(logits.shape) == (1, 5, 10)
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=True)
    assert checkpoint["epoch"] == 36  # zero-based metadata: selected epoch 37
    assert checkpoint["selection_metric"] == "postprocessed_exact_match"
