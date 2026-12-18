"""Recorded, provenance-labeled values shown on the Phase 1 Overview."""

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


OFFICIAL_TEST = {
    "digit_accuracy": "98.58%",
    "exact_match": "93.50%",
    "provenance": "Official test results recorded in Colab; not rerun locally.",
}

DATASET = {
    "five_digit_images": "13,867",
    "revision": "Dryad five-digit training-label revision, 04 Dec 2026.",
}

MODEL_VERSIONS = (
    ModelVersion("V1", 34.40, "32 × 160 px", "15 epochs", "13", "Strong CNN run"),
    ModelVersion("V2", 47.20, "32 × 160 px", "25 epochs", "21", "25-epoch CNN run"),
    ModelVersion("V3", 64.11, "48 × 160 px", "25 epochs", "23", "Aspect-preserving CNN run"),
    ModelVersion("V4", 79.88, "48 × 160 px", "40 epochs maximum", "37", "Frozen strong checkpoint"),
)

INTEGRITY_CHECKS = (
    ("missing_images", 0),
    ("shared_paths", 0),
    ("cross_duplicates", 0),
    ("label_overlap", 0),
)

AUDIT_PROVENANCE = (
    "Previously reported full-split integrity audit; this page does not rerun the audit."
)
