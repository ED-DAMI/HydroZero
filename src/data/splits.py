"""Création reproductible des fichiers de séparation des données.

Deux familles de fonctions cohabitent dans ce module :

* ``create_official_splits`` / ``verify_splits`` : chaîne **officielle** du projet.
  Elle lit les vrais CSV du Word-Wheel Water Meter Dataset (sous-ensemble 5 chiffres),
  utilise les étiquettes révisées du 04/12/2026, garde le test officiel intact et extrait
  la validation du train **par groupes d'index** (toutes les photos d'un même index vont
  dans le même ensemble).
* ``load_manifest`` / ``create_splits`` : ancienne chaîne, conservée telle quelle pour ne pas
  casser les tests existants. Elle déduit l'étiquette du *nom du fichier*, ce qui est faux
  pour ce dataset : ne plus l'utiliser pour les expériences.

Commande (à lancer depuis la racine du projet, car les chemins écrits sont relatifs) :

    uv run python -m src.data.splits --raw data/raw --out data/splits --seed 42
    uv run python -m src.data.splits --out data/splits --verify
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}

# --- Organisation du dataset officiel (relative à ``data/raw``) -------------------------
DATASET_DIR = Path("Word-Wheel_Water_Meter_Dataset/recognition/recognition_5-digit")
REVISED_TRAIN_CSV = Path("revised_recognition_5-digit_train_label/5-digit_train_rec_label_CSV.csv")
TRAIN_CSV = "train/5-digit_train_rec_label_CSV.csv"
TRAIN_IMAGES = "train/5-digit_train_img"
TEST_CSV = "test/5-digit_test_rec_label_CSV.csv"
TEST_IMAGES = "test/5-digit_test_img"

# Les CSV officiels n'ont pas d'en-tête : nom du fichier, index, puis 3 colonnes de situation.
RAW_COLUMNS = ["file", "label", "c3", "c4", "c5"]
LABEL_REGEX = r"[0-9]{5}"


def read_official_csv(csv_path: Path, image_dir: Path) -> pd.DataFrame:
    """Lit un CSV officiel sans rien corriger en silence.

    Lève une erreur si une étiquette n'a pas exactement cinq chiffres, si un nom de fichier
    est dupliqué ou si une image est absente du disque.
    """
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV introuvable : {csv_path}")
    if not image_dir.is_dir():
        raise FileNotFoundError(f"Dossier d'images introuvable : {image_dir}")
    frame = pd.read_csv(csv_path, header=None, names=RAW_COLUMNS, dtype=str, keep_default_na=False)
    invalid = frame[~frame["label"].str.fullmatch(LABEL_REGEX)]
    if not invalid.empty:
        raise ValueError(
            f"{len(invalid)} étiquette(s) invalide(s) dans {csv_path.name}, "
            f"par exemple : {invalid['label'].head(3).tolist()}"
        )
    duplicated = int(frame["file"].duplicated().sum())
    if duplicated:
        raise ValueError(f"{duplicated} nom(s) de fichier dupliqué(s) dans {csv_path.name}.")
    missing = [name for name in frame["file"] if not (image_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"{len(missing)} image(s) du CSV absente(s) de {image_dir}, par exemple : {missing[:3]}"
        )
    frame["image_path"] = [
        Path(os.path.relpath(image_dir / name)).as_posix() for name in frame["file"]
    ]
    return frame


def split_train_validation(
    frame: pd.DataFrame, val_ratio: float = 0.15, seed: int = 42
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extrait la validation du train en gardant chaque index dans un seul ensemble."""
    if not 0 < val_ratio < 1:
        raise ValueError("val_ratio doit être strictement compris entre 0 et 1.")
    splitter = GroupShuffleSplit(n_splits=1, test_size=val_ratio, random_state=seed)
    train_idx, val_idx = next(splitter.split(frame, groups=frame["label"]))
    return (
        frame.iloc[train_idx].reset_index(drop=True),
        frame.iloc[val_idx].reset_index(drop=True),
    )


def _sha256(path: Path) -> str:
    """Empreinte du fichier, insensible aux fins de ligne (Windows / Linux)."""
    content = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def create_official_splits(
    raw_dir: Path,
    output_dir: Path,
    seed: int = 42,
    val_ratio: float = 0.15,
    use_revised: bool = True,
) -> dict[str, Path]:
    """Écrit train/val/test.csv (colonnes ``image_path,label``) et ``manifest.json``."""
    dataset = raw_dir / DATASET_DIR
    train_csv = raw_dir / REVISED_TRAIN_CSV if use_revised else dataset / TRAIN_CSV
    train_all = read_official_csv(train_csv, dataset / TRAIN_IMAGES)
    test = read_official_csv(dataset / TEST_CSV, dataset / TEST_IMAGES)
    train, val = split_train_validation(train_all, val_ratio=val_ratio, seed=seed)

    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for name, rows in {"train": train, "val": val, "test": test}.items():
        path = output_dir / f"{name}.csv"
        rows[["image_path", "label"]].to_csv(path, index=False, lineterminator="\n")
        paths[name] = path

    manifest = {
        "seed": seed,
        "val_ratio": val_ratio,
        "label_source": Path(os.path.relpath(train_csv)).as_posix(),
        "images": {name: len(pd.read_csv(path)) for name, path in paths.items()},
        "unique_labels": {
            "train": int(train["label"].nunique()),
            "val": int(val["label"].nunique()),
            "test": int(test["label"].nunique()),
        },
        "train_val_shared_labels": len(set(train["label"]) & set(val["label"])),
        "test_images_with_label_seen_in_train_official": int(
            test["label"].isin(set(train_all["label"])).sum()
        ),
        "sha256": {name: _sha256(path) for name, path in paths.items()},
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return paths


def verify_splits(output_dir: Path) -> dict:
    """Contrôle l'intégrité des splits ; lève ``ValueError`` listant tous les problèmes."""
    manifest_path = output_dir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifeste introuvable : {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    frames: dict[str, pd.DataFrame] = {}
    problems: list[str] = []
    for name in ("train", "val", "test"):
        path = output_dir / f"{name}.csv"
        if not path.is_file():
            problems.append(f"{name}.csv est absent.")
            continue
        frame = pd.read_csv(path, dtype={"label": str}, keep_default_na=False)
        frames[name] = frame
        if not frame["label"].str.fullmatch(LABEL_REGEX).all():
            problems.append(f"{name}.csv contient des étiquettes qui ne sont pas à cinq chiffres.")
        if len(frame) != manifest["images"][name]:
            problems.append(
                f"{name}.csv : {len(frame)} lignes, le manifeste en annonce "
                f"{manifest['images'][name]}."
            )
        if _sha256(path) != manifest["sha256"][name]:
            problems.append(f"{name}.csv a été modifié depuis la génération (empreinte).")
    if len(frames) == 3:
        files = {name: set(frame["image_path"]) for name, frame in frames.items()}
        for first, second in (("train", "val"), ("train", "test"), ("val", "test")):
            if files[first] & files[second]:
                problems.append(f"Des images sont communes à {first} et {second}.")
        if set(frames["train"]["label"]) & set(frames["val"]["label"]):
            problems.append("Des index sont communs à train et val (découpage non groupé).")
    if problems:
        raise ValueError("Contrôle des splits échoué :\n- " + "\n- ".join(problems))
    return manifest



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
            lambda value: (
                str((raw_dir / value).resolve()) if not Path(value).is_absolute() else str(value)
            )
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
    """Interface en ligne de commande : création ou vérification des splits officiels."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--out", type=Path, default=Path("data/splits"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument(
        "--original-labels",
        action="store_true",
        help="Utiliser les étiquettes d'origine au lieu de la version révisée du 04/12/2026.",
    )
    parser.add_argument("--verify", action="store_true", help="Contrôler les splits existants.")
    args = parser.parse_args()
    if args.verify:
        manifest = verify_splits(args.out)
        print("Splits valides :", manifest["images"])
        return
    paths = create_official_splits(
        args.raw,
        args.out,
        seed=args.seed,
        val_ratio=args.val_ratio,
        use_revised=not args.original_labels,
    )
    for name, path in paths.items():
        print(f"{name}: {path}")
    print(f"manifeste: {args.out / 'manifest.json'}")


if __name__ == "__main__":
    main()