"""Regression checks for the Overview's documented scientific data sources."""

from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
import pytest

from app.ui.i18n import text
from app.ui.illustrations import meter_illustration
from app.ui.overview_data import (
    DATASET,
    INTEGRITY_CHECKS,
    MODEL_VERSIONS,
    OFFICIAL_TEST,
    RECORDED_VALIDATION_EXAMPLE,
)


def test_overview_meter_displays_the_verified_leading_zero_reading():
    sample = RECORDED_VALIDATION_EXAMPLE
    markup = meter_illustration(
        label="Recorded validation example 00029", reading=sample["prediction"]
    )

    class MeterParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.digits = []
            self.classes = []

        def handle_starttag(self, tag, attrs):
            attributes = dict(attrs)
            classes = attributes.get("class", "").split()
            self.classes.extend(classes)
            if "hz-meter-digit" in classes:
                self.pending_digit = True

        def handle_data(self, data):
            if getattr(self, "pending_digit", False):
                self.digits.append(data)
                self.pending_digit = False

    parser = MeterParser()
    parser.feed(markup)
    digit_values = parser.digits
    assert digit_values == list("00029")
    assert "is-coral" in parser.classes
    assert "hz-meter-display-overlay" in parser.classes
    assert "hz-meter-scan-line" in parser.classes
    assert sample["prediction"] == sample["ground_truth"] == "00029"
    assert "docs/website-validation-log.md" in sample["provenance"]
    assert Path(sample["checkpoint"]).is_file()


def test_meter_rejects_a_non_five_digit_reading():
    with pytest.raises(ValueError, match="exactly five digits"):
        meter_illustration(reading="29")


def test_recorded_homepage_sample_is_in_validation_split():
    sample = RECORDED_VALIDATION_EXAMPLE
    validation = pd.read_csv("data/splits/val.csv", dtype={"label": str})
    rows = validation[
        validation["image_path"].map(lambda value: Path(value).name) == sample["image"]
    ]
    assert len(rows) == 1
    assert str(rows.iloc[0]["label"]) == sample["ground_truth"]
    assert Path(sample["image_path"]).is_file()


def test_overview_recorded_metrics_have_project_provenance():
    assert OFFICIAL_TEST["exact_match"] == "93.50%"
    assert OFFICIAL_TEST["digit_accuracy"] == "98.58%"
    assert "docs/cnn-multihead-aspect-ratio-results.md" in OFFICIAL_TEST["provenance"]
    assert DATASET["five_digit_images"] == "13,867"
    assert "10.5061/dryad.7d7wm3860" in DATASET["source"]
    assert [version.exact_match for version in MODEL_VERSIONS] == [34.40, 47.20, 64.11, 79.88]
    assert all(
        "cnn-multihead-aspect-ratio-results.md" in version.source for version in MODEL_VERSIONS
    )
    assert len(INTEGRITY_CHECKS) == 4
    assert "previously reported" in text("en", "audit_ring_label")
    assert text("en", "all_clear") == "Recorded audit"


def test_unimplemented_pages_report_unavailability_in_both_languages():
    assert "not available yet" in text("en", "future_title")
    assert "pas encore disponible" in text("fr", "future_title")


def test_recorded_meter_caption_and_alt_text_are_bilingual():
    for lang in ("en", "fr"):
        label = text(lang, "meter_aria").format(
            reading="00029",
            image="train889.jpg",
            model="CNN multi-head ResNet18",
            epoch=37,
        )
        caption = text(lang, "illustration").format(
            reading="00029",
            image="train889.jpg",
            model="CNN multi-head ResNet18",
            epoch=37,
        )
        assert "00029" in label and "train889.jpg" in label
        assert "00029" in caption and "train889.jpg" in caption
