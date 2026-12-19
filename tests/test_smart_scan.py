"""Targeted tests for the Clear Water scan data adapter and passport records."""

import csv
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from app.ui import session_store
from app.ui.navigation import _url
from app.ui.overview import _page_href
from app.ui.scan_data import (
    compact_image_data_uri,
    crop_rgb_image,
    decode_rgb_image,
    estimate_image_quality,
    make_passport,
    passport_report_html,
    validate_five_digit_reading,
    validation_difficulty_tags,
    validation_examples,
)
from app.ui.session_store import (
    MAX_RECORDS_PER_SESSION,
    add_reading,
    current_session_id,
    get_reading,
    list_readings,
)
from app.ui.smart_scan import _local_models


def _tag_csv(path: Path, rows: list[dict[str, str]]) -> None:
    fields = ["name", "split", "label", "blur", "low_contrast", "glare", "dark", "half_digit"]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_decode_rgb_image_preserves_color_and_rejects_invalid_payload():
    buffer = __import__("io").BytesIO()
    Image.new("RGB", (8, 5), (20, 80, 140)).save(buffer, format="PNG")
    decoded = decode_rgb_image(buffer.getvalue())

    assert decoded.shape == (5, 8, 3)
    assert decoded[0, 0].tolist() == [20, 80, 140]
    with pytest.raises(ValueError, match="not a readable image"):
        decode_rgb_image(b"not an image")
    with pytest.raises(ValueError, match="empty"):
        decode_rgb_image(b"")


def test_crop_percentages_clamp_to_image_edges_and_return_copy():
    image = np.arange(10 * 20 * 3, dtype=np.uint8).reshape(10, 20, 3)
    cropped = crop_rgb_image(image, left=80, top=70, width=100, height=100)

    assert cropped.shape == (3, 4, 3)
    assert cropped is not image
    assert np.array_equal(cropped, image[7:, 16:])
    with pytest.raises(ValueError, match="outside"):
        crop_rgb_image(image, left=100, top=0, width=20, height=20)


def test_quality_output_is_labeled_metrics_from_input_pixels():
    image = np.zeros((20, 40, 3), dtype=np.uint8)
    result = estimate_image_quality(image)

    assert result["brightness_mean"] == 0
    assert result["contrast_std"] == 0
    assert result["sharpness_laplacian_variance"] == 0


def test_local_model_discovery_separates_usable_and_missing_checkpoints(monkeypatch):
    expected = "cnn_multihead_strong_aspect_40ep"
    existing = {f"{expected}.yaml", f"{expected}.pt"}
    monkeypatch.setattr(Path, "is_file", lambda path: path.name in existing)

    available, unavailable = _local_models()

    assert available == [(expected, "CNN multi-head · ResNet18 · 48×160")]
    assert len(unavailable) == 6
    assert any(label == "ViT multi-head" for label, _detail in unavailable)
    assert any(label == "CRNN + CTC" for label, _detail in unavailable)


def test_validation_gallery_reads_only_validation_paths(tmp_path, monkeypatch):
    root = tmp_path / "data" / "splits"
    root.mkdir(parents=True)
    (tmp_path / "val.jpg").write_bytes(b"val")
    (tmp_path / "test.jpg").write_bytes(b"test")
    (root / "val.csv").write_text("image_path,label\nval.jpg,00029\n", encoding="utf-8")
    (root / "test.csv").write_text("image_path,label\ntest.jpg,99999\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert validation_examples() == [
        {"path": "val.jpg", "name": "val.jpg", "label": "00029", "split": "val"}
    ]


def test_validation_tags_match_split_filename_and_label_and_keep_unknown(tmp_path):
    path = tmp_path / "tags.csv"
    _tag_csv(
        path,
        [
            {
                "name": "train9.jpg",
                "split": "train",
                "label": "00029",
                "blur": "True",
                "low_contrast": "False",
                "glare": "False",
                "dark": "False",
                "half_digit": "True",
            },
            {
                "name": "test9.jpg",
                "split": "test",
                "label": "99999",
                "blur": "False",
                "low_contrast": "False",
                "glare": "False",
                "dark": "False",
                "half_digit": "False",
            },
            {
                "name": "val9.jpg",
                "split": "val",
                "label": "00029",
                "blur": "True",
                "low_contrast": "False",
                "glare": "True",
                "dark": "False",
                "half_digit": "",
            },
        ],
    )

    result = validation_difficulty_tags("val9.jpg", "00029", path)
    assert result == {
        "blur": True,
        "low_contrast": False,
        "glare": True,
        "dark": False,
        "half_digit": None,
    }
    assert validation_difficulty_tags("train9.jpg", "00029", path) is None
    assert validation_difficulty_tags("upload.jpg", "00029", path) is None


def test_validation_tags_reject_mismatched_label_and_duplicates(tmp_path):
    path = tmp_path / "tags.csv"
    row = {
        "name": "val1.jpg",
        "split": "val",
        "label": "00029",
        "blur": "False",
        "low_contrast": "False",
        "glare": "False",
        "dark": "False",
        "half_digit": "",
    }
    _tag_csv(path, [row])
    with pytest.raises(ValueError, match="does not match"):
        validation_difficulty_tags("val1.jpg", "00028", path)
    _tag_csv(path, [row, row])
    with pytest.raises(ValueError, match="Duplicate"):
        validation_difficulty_tags("val1.jpg", "00029", path)


@pytest.mark.parametrize("value", ["29", "0002a", "000290", "１２３４５"])
def test_five_digit_correction_validation_is_strict(value):
    with pytest.raises(ValueError, match="exactly five digits"):
        validate_five_digit_reading(value)


def test_passport_keeps_leading_zeros_and_separates_ai_from_human_reading():
    passport = make_passport(
        reading="00029",
        scores=[0.9, 0.9, 0.9, 0.9, 0.7],
        model_id="cnn_multihead_strong_aspect_40ep",
        model_label="CNN multi-head · ResNet18 · 48×160",
        elapsed_ms=42.3,
        source_name="train889.jpg",
        source_kind="validation_demo",
        original_data_uri="data:image/jpeg;base64,AA==",
        crop_data_uri="data:image/jpeg;base64,AQ==",
    )

    assert passport["prediction"] == "00029"
    assert passport["final_reading"] is None
    assert passport["verification"] == "pending"
    assert passport["elapsed_ms"] == 42.3
    assert passport["id"].startswith("HZ-")


def test_passport_rejects_missing_digit_score_and_nonfinite_time():
    args = dict(
        reading="00029",
        scores=[0.9] * 5,
        model_id="reader",
        model_label="Reader",
        elapsed_ms=1.0,
        source_name="a.jpg",
        source_kind="upload",
        original_data_uri="data:",
        crop_data_uri="data:",
    )
    with pytest.raises(ValueError, match="five finite"):
        make_passport(**(args | {"scores": [0.9] * 4}))
    with pytest.raises(ValueError, match="finite"):
        make_passport(**(args | {"elapsed_ms": float("nan")}))


def test_report_is_printable_embeds_images_and_escapes_user_text():
    image = np.full((24, 48, 3), 127, dtype=np.uint8)
    data_uri = compact_image_data_uri(image)
    passport = make_passport(
        reading="00029",
        scores=[0.9] * 5,
        model_id="reader",
        model_label="<script>bad</script>",
        elapsed_ms=12,
        source_name="meter.jpg",
        source_kind="upload",
        original_data_uri=data_uri,
        crop_data_uri=data_uri,
    )
    report = passport_report_html(passport)

    assert "@media print" in report
    assert 'src="data:image/jpeg;base64,' in report
    assert "&lt;script&gt;bad&lt;/script&gt;" in report
    assert "00029" in report


def test_session_history_survives_page_state_and_is_bounded():
    session_id = __import__("secrets").token_hex(16)
    other_session_id = __import__("secrets").token_hex(16)
    first = {"id": "first"}
    add_reading(session_id, first)

    assert list_readings(session_id) == [first]
    assert list_readings(other_session_id) == []
    assert get_reading(other_session_id, "first") is None
    assert get_reading(session_id, "first") is first
    assert get_reading(session_id, "missing") is None

    for index in range(MAX_RECORDS_PER_SESSION + 2):
        add_reading(session_id, {"id": f"record-{index}"})

    retained = list_readings(session_id)
    assert len(retained) == MAX_RECORDS_PER_SESSION
    assert retained[0]["id"] == f"record-{MAX_RECORDS_PER_SESSION + 1}"
    assert get_reading(session_id, "first") is None


def test_session_history_key_is_private_to_streamlit_state(monkeypatch):
    monkeypatch.setattr(session_store, "browser_session_key", lambda: None)
    legacy_query = {"sid": "a" * 32}
    first_state = {}
    monkeypatch.setattr(
        session_store,
        "st",
        SimpleNamespace(query_params=legacy_query, session_state=first_state),
    )

    first_id = current_session_id()
    assert current_session_id() == first_id
    assert first_id != "a" * 32
    assert "sid" not in legacy_query
    add_reading(first_id, {"id": "private-passport"})

    second_query = {"sid": first_id}
    second_state = {}
    monkeypatch.setattr(
        session_store,
        "st",
        SimpleNamespace(query_params=second_query, session_state=second_state),
    )
    second_id = current_session_id()

    assert second_id != first_id
    assert "sid" not in second_query
    assert list_readings(second_id) == []
    assert get_reading(second_id, "private-passport") is None


def test_browser_session_keys_survive_reload_without_using_the_url(monkeypatch):
    first_query = {"sid": "legacy-bearer-value"}
    first_state = {}
    monkeypatch.setattr(session_store, "browser_session_key", lambda: "a" * 32)
    monkeypatch.setattr(
        session_store,
        "st",
        SimpleNamespace(query_params=first_query, session_state=first_state),
    )
    first_id = current_session_id()
    add_reading(first_id, {"id": "browser-private-passport"})

    # A full-page app navigation creates fresh Streamlit state, but the same tab
    # returns the opaque key from sessionStorage and can continue its history.
    reloaded_state = {}
    monkeypatch.setattr(
        session_store,
        "st",
        SimpleNamespace(query_params={}, session_state=reloaded_state),
    )
    assert current_session_id() == first_id
    assert get_reading(first_id, "browser-private-passport") is not None

    # A second tab/browser receives its own key even when the copied URL has the
    # same legacy sid value.
    second_query = {"sid": "legacy-bearer-value"}
    monkeypatch.setattr(session_store, "browser_session_key", lambda: "b" * 32)
    monkeypatch.setattr(
        session_store,
        "st",
        SimpleNamespace(query_params=second_query, session_state={}),
    )
    second_id = current_session_id()
    assert second_id != first_id
    assert list_readings(second_id) == []
    assert "sid" not in first_query and "sid" not in second_query


def test_navigation_urls_do_not_expose_session_tokens():
    assert "sid" not in _url("scan", "en")
    assert "sid" not in _page_href("scan", "fr")
