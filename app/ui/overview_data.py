"""Recorded, provenance-labeled values shown on the Clear Water Overview."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelVersion:
    version: str
    exact_match: float
    image_size: str
    epochs: str
    selected_epoch: str
    checkpoint: str
    source: str


OFFICIAL_TEST = {
    "digit_accuracy": "98.58%",
    "exact_match": "93.50%",
    "provenance": (
        "docs/cnn-multihead-aspect-ratio-results.md; official test recorded in Colab, "
        "not rerun locally."
    ),
}

DATASET = {
    "five_digit_images": "13,867",
    "revision": "Dryad five-digit training-label revision, 04 Dec 2026.",
    "source": "Dryad DOI 10.5061/dryad.7d7wm3860; README.md dataset description.",
}

RECORDED_VALIDATION_EXAMPLE = {
    "split": "validation",
    "image": "train889.jpg",
    "image_path": (
        "data/raw/Word-Wheel_Water_Meter_Dataset/recognition/recognition_5-digit/"
        "train/5-digit_train_img/train889.jpg"
    ),
    "ground_truth": "00029",
    "prediction": "00029",
    "model_id": "cnn_multihead_strong_aspect_40ep",
    "model_label": "CNN multi-head ResNet18",
    "checkpoint": "models/cnn_multihead_strong_aspect_40ep.pt",
    "checkpoint_sha256": "875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222",
    "epoch": 37,
    "provenance": (
        "docs/website-validation-log.md; docs/cnn-multihead-aspect-ratio-results.md"
    ),
}

HISTORY_SOURCE = "Colab outputs summarized in docs/cnn-multihead-aspect-ratio-results.md."
MODEL_VERSIONS = (
    ModelVersion(
        "V1", 34.40, "32 x 160 px", "15 epochs", "13", "Strong CNN run", HISTORY_SOURCE
    ),
    ModelVersion(
        "V2", 47.20, "32 x 160 px", "25 epochs", "21", "25-epoch CNN run", HISTORY_SOURCE
    ),
    ModelVersion(
        "V3", 64.11, "48 x 160 px", "25 epochs", "23", "Aspect-preserving CNN run", HISTORY_SOURCE
    ),
    ModelVersion(
        "V4",
        79.88,
        "48 x 160 px",
        "40 epochs maximum",
        "37",
        "Frozen strong checkpoint",
        "Full local validation reproduction in docs/cnn-multihead-aspect-ratio-results.md.",
    ),
)

INTEGRITY_CHECKS = (
    ("missing_images", 0),
    ("shared_paths", 0),
    ("cross_duplicates", 0),
    ("label_overlap", 0),
)

AUDIT_PROVENANCE = (
    "Previously reported full-split audit in docs/cnn-multihead-aspect-ratio-results.md; "
    "this page does not rerun it."
)
