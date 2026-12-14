"""Tests des splits officiels : étiquettes, test intact, validation groupée, intégrité."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from src.data.splits import (
    DATASET_DIR,
    REVISED_TRAIN_CSV,
    TEST_CSV,
    TEST_IMAGES,
    TRAIN_CSV,
    TRAIN_IMAGES,
    create_official_splits,
    verify_splits,
)

N_LABELS = 12
PER_LABEL = 5  # plusieurs photos par index, comme dans le vrai dataset


def _write_csv(path: Path, rows: list[tuple[str, str]]) -> None:
    """Écrit un CSV officiel : sans en-tête, 5 colonnes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{name},{label},0,0,0" for name, label in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _touch_images(folder: Path, names: list[str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_bytes(b"x")


@pytest.fixture
def raw_dir(tmp_path, monkeypatch) -> Path:
    """Faux dataset au format officiel ; les chemins écrits sont relatifs à tmp_path."""
    monkeypatch.chdir(tmp_path)
    raw = tmp_path / "data" / "raw"
    dataset = raw / DATASET_DIR
    train = [
        (f"train{i}.jpg", f"{i // PER_LABEL:05d}")  # 00000, 00001, ... zéros initiaux
        for i in range(N_LABELS * PER_LABEL)
    ]
    test = [(f"test{i}.jpg", f"{i % 4:05d}") for i in range(8)]  # index déjà vus en train
    revised = list(train)
    revised[7] = ("train7.jpg", "00099")  # une correction du patch
    _touch_images(dataset / TRAIN_IMAGES, [name for name, _ in train])
    _touch_images(dataset / TEST_IMAGES, [name for name, _ in test])
    _write_csv(dataset / TRAIN_CSV, train)
    _write_csv(dataset / TEST_CSV, test)
    _write_csv(raw / REVISED_TRAIN_CSV, revised)
    return raw


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"label": str}, keep_default_na=False)


def _by_file(*frames: pd.DataFrame) -> dict[str, str]:
    """Associe chaque nom de fichier à son label."""
    merged = pd.concat(frames)
    names = merged["image_path"].map(lambda value: Path(value).name)
    return dict(zip(names, merged["label"], strict=True))


def test_labels_keep_leading_zeros_and_five_digits(raw_dir, tmp_path):
    paths = create_official_splits(raw_dir, tmp_path / "splits", val_ratio=0.25)
    for path in paths.values():
        frame = _read(path)
        assert frame["label"].str.fullmatch(r"[0-9]{5}").all()
    assert "00000" in set(_read(paths["train"])["label"]) | set(_read(paths["val"])["label"])


def test_labels_come_from_csv_not_from_file_name(raw_dir, tmp_path):
    paths = create_official_splits(raw_dir, tmp_path / "splits", val_ratio=0.25)
    by_file = _by_file(_read(paths["train"]), _read(paths["val"]))
    assert by_file["train12.jpg"] == "00002"  # 12 // 5, pas "00012"
    assert by_file["train52.jpg"] == "00010"  # 52 // 5, pas "00052"


def test_revised_labels_are_used_by_default(raw_dir, tmp_path):
    paths = create_official_splits(raw_dir, tmp_path / "revised", val_ratio=0.25)
    by_file = _by_file(_read(paths["train"]), _read(paths["val"]))
    assert by_file["train7.jpg"] == "00099"
    original = create_official_splits(
        raw_dir, tmp_path / "original", val_ratio=0.25, use_revised=False
    )
    by_file = _by_file(_read(original["train"]), _read(original["val"]))
    assert by_file["train7.jpg"] == "00001"


def test_official_test_set_is_untouched(raw_dir, tmp_path):
    paths = create_official_splits(raw_dir, tmp_path / "splits", val_ratio=0.25)
    test = _read(paths["test"])
    official = pd.read_csv(
        raw_dir / DATASET_DIR / TEST_CSV, header=None, dtype=str, keep_default_na=False
    )
    assert test["image_path"].map(lambda p: Path(p).name).tolist() == official[0].tolist()
    assert test["label"].tolist() == official[1].tolist()


def test_validation_is_grouped_by_label_and_complete(raw_dir, tmp_path):
    paths = create_official_splits(raw_dir, tmp_path / "splits", val_ratio=0.25)
    train, val = _read(paths["train"]), _read(paths["val"])
    assert not set(train["label"]) & set(val["label"])
    assert not set(train["image_path"]) & set(val["image_path"])
    assert len(train) + len(val) == N_LABELS * PER_LABEL
    assert len(val) > 0


def test_same_seed_gives_identical_files_and_other_seed_differs(raw_dir, tmp_path):
    first = create_official_splits(raw_dir, tmp_path / "a", seed=42, val_ratio=0.25)
    second = create_official_splits(raw_dir, tmp_path / "b", seed=42, val_ratio=0.25)
    other = create_official_splits(raw_dir, tmp_path / "c", seed=7, val_ratio=0.25)
    assert first["val"].read_bytes() == second["val"].read_bytes()
    assert first["train"].read_bytes() == second["train"].read_bytes()
    assert first["val"].read_bytes() != other["val"].read_bytes()


def test_manifest_reports_test_overlap_with_train(raw_dir, tmp_path):
    out = tmp_path / "splits"
    create_official_splits(raw_dir, out, val_ratio=0.25)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["train_val_shared_labels"] == 0
    assert manifest["test_images_with_label_seen_in_train_official"] == 8
    assert manifest["images"]["test"] == 8


def test_invalid_label_is_rejected_not_padded(raw_dir, tmp_path):
    csv = raw_dir / DATASET_DIR / TEST_CSV
    csv.write_text("test0.jpg,427,0,0,0\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalide"):
        create_official_splits(raw_dir, tmp_path / "splits", val_ratio=0.25)


def test_missing_image_is_reported(raw_dir, tmp_path):
    (raw_dir / DATASET_DIR / TEST_IMAGES / "test3.jpg").unlink()
    with pytest.raises(FileNotFoundError, match="absente"):
        create_official_splits(raw_dir, tmp_path / "splits", val_ratio=0.25)


def test_verify_accepts_valid_splits_and_detects_tampering(raw_dir, tmp_path):
    out = tmp_path / "splits"
    paths = create_official_splits(raw_dir, out, val_ratio=0.25)
    assert verify_splits(out)["images"]["test"] == 8
    leaked = _read(paths["val"]).iloc[[0]]
    pd.concat([_read(paths["train"]), leaked]).to_csv(
        paths["train"], index=False, lineterminator="\n"
    )
    with pytest.raises(ValueError, match="Contrôle des splits échoué"):
        verify_splits(out)
