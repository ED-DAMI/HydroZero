"""Création reproductible des fichiers de séparation des données."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def _format_label(value: object) -> str:
    """Valide et complète une étiquette numérique sur cinq caractères."""
    text = str(value).strip()
    if not text.isdigit() or len(text) > 5:
        raise ValueError(f"Étiquette invalide {value!r} : cinq chiffres au maximum sont requis.")
    return text.zfill(5)


def load_manifest(raw_dir: Path, manifest: Path | None = None) -> pd.DataFrame:
    """Charge un manifeste ou déduit les index des noms de fichiers."""
    csv_path = manifest or raw_dir / "labels.csv"
    if csv_path.is_file():
        frame = pd.read_csv(csv_path, dtype={"label": str}, keep_default_na=False)
        if not {"image_path", "label"}.issubset(frame.columns):
            raise ValueError("Le CSV doit contenir les colonnes image_path et label.")
        frame["image_path"] = frame["image_path"].map(
            lambda value: str((raw_dir / value).resolve())
            if not Path(value).is_absolute()
            else str(value)
        )
        frame["label"] = frame["label"].map(_format_label)
        missing = [path for path in frame["image_path"] if not Path(path).is_file()]
        if missing:
            raise FileNotFoundError(f"{len(missing)} image(s) du manifeste sont absentes.")
        return frame[["image_path", "label"]]

    records: list[dict[str, str]] = []
    for path in sorted(raw_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        match = re.search(r"(?<!\d)(\d{1,5})(?!\d)", path.stem)
        if match:
            records.append(
                {"image_path": str(path.resolve()), "label": _format_label(match.group(1))}
            )
    if not records:
        raise FileNotFoundError(
            f"Aucune image avec index détectable dans son nom et aucun manifeste {csv_path}."
        )
    return pd.DataFrame.from_records(records, columns=["image_path", "label"])


def create_splits(
    raw_dir: Path,
    output_dir: Path,
    seed: int = 42,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    manifest: Path | None = None,
) -> dict[str, Path]:
    """Écrit train/val/test.csv avec un mélange déterministe."""
    if val_ratio <= 0 or test_ratio <= 0 or val_ratio + test_ratio >= 1:
        raise ValueError("val_ratio et test_ratio doivent être positifs et leur somme < 1.")
    frame = load_manifest(raw_dir, manifest)
    if frame.empty:
        raise ValueError("Le jeu de données ne contient aucune entrée.")
    indices = np.random.default_rng(seed).permutation(len(frame))
    test_count = max(1, round(len(frame) * test_ratio)) if len(frame) >= 3 else 0
    val_count = max(1, round(len(frame) * val_ratio)) if len(frame) >= 3 else 0
    while test_count + val_count >= len(frame):
        if val_count >= test_count:
            val_count -= 1
        else:
            test_count -= 1
    train_end = len(frame) - val_count - test_count
    parts = {
        "train": frame.iloc[indices[:train_end]],
        "val": frame.iloc[indices[train_end : train_end + val_count]],
        "test": frame.iloc[indices[train_end + val_count :]],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for split, rows in parts.items():
        path = output_dir / f"{split}.csv"
        rows.to_csv(path, index=False)
        paths[split] = path
    return paths


def main() -> None:
    """Interface en ligne de commande de création des splits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--out", type=Path, default=Path("data/splits"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    for name, path in create_splits(args.raw, args.out, seed=args.seed, manifest=args.manifest).items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
