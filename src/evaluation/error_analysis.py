"""Analyse des performances par condition annotée."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import yaml

from src.evaluation.metrics import exact_match
from src.inference.pipeline import MeterReadingPipeline

TAG_COLUMNS = ["blur", "glare", "half_digit", "low_contrast"]


def create_tag_template(output: Path) -> Path:
    """Crée un modèle d'annotation vide, sans inventer des tags visuels."""
    split_files = [Path(f"data/splits/{split}.csv") for split in ("train", "val", "test")]
    existing = [path for path in split_files if path.is_file()]
    if not existing:
        frame = pd.DataFrame(columns=["image_path", *TAG_COLUMNS])
    else:
        frame = pd.concat(
            [
                pd.read_csv(path, dtype={"label": str}, keep_default_na=False)[["image_path"]]
                for path in existing
            ],
            ignore_index=True,
        ).drop_duplicates()
        for tag in TAG_COLUMNS:
            frame[tag] = ""
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    print(f"Modèle créé : annotez manuellement les colonnes {', '.join(TAG_COLUMNS)}.")
    return output


def analyze(config: Path, weights: Path | None, tags_path: Path) -> pd.DataFrame:
    """Évalue l'exact match sur chaque sous-groupe annoté."""
    options = yaml.safe_load(config.read_text(encoding="utf-8"))
    test = pd.read_csv(options["data"]["test"], dtype={"label": str}, keep_default_na=False)
    pipeline = MeterReadingPipeline.from_config(options, weights)
    test["prediction"] = [pipeline.read(path).text for path in test["image_path"]]
    tags = pd.read_csv(tags_path, keep_default_na=False)
    merged = test.merge(tags, on="image_path", how="left")
    rows = []
    for tag in TAG_COLUMNS:
        selected = merged[tag].astype(str).str.strip().str.lower().isin({"1", "true", "yes", "oui"})
        if selected.any():
            rows.append(
                {"tag": tag, "count": int(selected.sum()), "exact_match": exact_match(
                    merged.loc[selected, "prediction"].tolist(), merged.loc[selected, "label"].tolist()
                )}
            )
        else:
            print(f"Aucun exemple annoté pour le tag {tag}.")
    report = pd.DataFrame(rows, columns=["tag", "count", "exact_match"])
    output = Path("experiments") / f"{config.stem}_error_analysis.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(output, index=False)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--make-tags", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("data/tags.csv"))
    parser.add_argument("--config", type=Path)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--tags", type=Path, default=Path("data/tags.csv"))
    args = parser.parse_args()
    if args.make_tags:
        create_tag_template(args.out)
        return
    if args.config is None:
        parser.error("--config est requis sauf si --make-tags est utilisé.")
    print(analyze(args.config, args.weights, args.tags))


if __name__ == "__main__":
    main()
