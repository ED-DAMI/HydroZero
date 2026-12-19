"""Validation-only data adapter tests for the scientific laboratories."""

import csv
from pathlib import Path

import pytest

from app.ui.lab_data import confirmed_half_digit_examples, validation_examples


def _write_tags(path: Path, rows: list[dict[str, str]]) -> None:
    fields = ["name", "split", "label", "blur", "low_contrast", "glare", "dark", "half_digit"]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_labs_read_only_validation_rows_and_keep_leading_zero_labels(tmp_path):
    split_dir = tmp_path / "data" / "splits"
    split_dir.mkdir(parents=True)
    (tmp_path / "val0.jpg").write_bytes(b"validation")
    (tmp_path / "test0.jpg").write_bytes(b"test")
    (split_dir / "val.csv").write_text(
        f"image_path,label\n{(tmp_path / 'val0.jpg').as_posix()},00029\n", encoding="utf-8"
    )
    (split_dir / "test.csv").write_text(
        f"image_path,label\n{(tmp_path / 'test0.jpg').as_posix()},99999\n", encoding="utf-8"
    )
    tags = tmp_path / "tags.csv"
    _write_tags(
        tags,
        [
            {
                "name": "val0.jpg",
                "split": "val",
                "label": "00029",
                "blur": "False",
                "low_contrast": "False",
                "glare": "False",
                "dark": "False",
                "half_digit": "",
            },
            {
                "name": "test0.jpg",
                "split": "test",
                "label": "99999",
                "blur": "False",
                "low_contrast": "False",
                "glare": "False",
                "dark": "False",
                "half_digit": "True",
            },
        ],
    )

    rows = validation_examples(limit=10, split_csv=split_dir / "val.csv", tags_csv=tags)

    assert len(rows) == 1
    assert rows[0]["label"] == "00029"
    assert rows[0]["split"] == "val"
    assert rows[0]["tags"]["half_digit"] is None
    assert confirmed_half_digit_examples(split_csv=split_dir / "val.csv", tags_csv=tags) == []


def test_annotation_join_rejects_duplicate_validation_name_and_label_mismatch(tmp_path):
    split_dir = tmp_path / "data" / "splits"
    split_dir.mkdir(parents=True)
    (tmp_path / "sample.jpg").write_bytes(b"image")
    split = split_dir / "val.csv"
    split.write_text(
        f"image_path,label\n{(tmp_path / 'sample.jpg').as_posix()},00029\n", encoding="utf-8"
    )
    tags = tmp_path / "tags.csv"
    row = {
        "name": "sample.jpg",
        "split": "val",
        "label": "00028",
        "blur": "False",
        "low_contrast": "False",
        "glare": "False",
        "dark": "False",
        "half_digit": "True",
    }
    _write_tags(tags, [row])
    with pytest.raises(ValueError, match="label mismatch"):
        validation_examples(split_csv=split, tags_csv=tags)
    _write_tags(tags, [row | {"label": "00029"}, row | {"label": "00029"}])
    with pytest.raises(ValueError, match="Duplicate"):
        validation_examples(split_csv=split, tags_csv=tags)


def test_gallery_sampling_is_deterministic_and_limit_one_is_supported(tmp_path):
    split_dir = tmp_path / "data" / "splits"
    split_dir.mkdir(parents=True)
    paths = []
    for index in range(5):
        name = f"val{index}.jpg"
        (tmp_path / name).write_bytes(b"image")
        paths.append(f"{(tmp_path / name).as_posix()},{index:05d}")
    split = split_dir / "val.csv"
    split.write_text("image_path,label\n" + "\n".join(paths) + "\n", encoding="utf-8")
    first = validation_examples(limit=1, split_csv=split, tags_csv=tmp_path / "missing.csv")
    second = validation_examples(limit=1, split_csv=split, tags_csv=tmp_path / "missing.csv")
    assert first == second
    assert len(first) == 1
