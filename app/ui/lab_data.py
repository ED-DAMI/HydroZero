"""Read-only validation data and difficulty-tag access for the AI laboratories."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

TAG_PATH = Path("notebooks/data/tags.csv")
TAG_FIELDS = ("blur", "low_contrast", "glare", "dark", "half_digit")


def _annotation_index(path: Path = TAG_PATH) -> dict[str, dict[str, Any]]:
    """Read validation annotations, rejecting duplicate names and retaining unknowns."""
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"name", "split", "label", *TAG_FIELDS}
        if not required.issubset(reader.fieldnames or []):
            return {}
        rows = [row for row in reader if row.get("split") == "val"]
    index: dict[str, dict[str, Any]] = {}
    for row in rows:
        name = row.get("name", "")
        if not name or name in index:
            raise ValueError(f"Duplicate or empty validation annotation name: {name!r}.")
        values: dict[str, bool | None] = {}
        for field in TAG_FIELDS:
            raw = (row.get(field) or "").strip().lower()
            values[field] = True if raw == "true" else False if raw == "false" else None
        index[name] = {"label": row.get("label", ""), "tags": values}
    return index


@st.cache_data(ttl=300, max_entries=8, show_spinner=False)
def validation_examples(
    *,
    limit: int = 120,
    half_digit: bool | None = None,
    split_csv: Path | str = "data/splits/val.csv",
    tags_csv: Path | str = TAG_PATH,
) -> list[dict[str, Any]]:
    """Return real, readable validation examples with exact filename/label tag joins.

    ``half_digit=None`` means no tag filter. Blank annotations stay unknown; they are
    never selected as confirmed negatives.
    """
    if limit < 1:
        raise ValueError("limit must be positive")
    csv_path = Path(split_csv)
    if not csv_path.is_file():
        return []
    try:
        frame = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    except (OSError, UnicodeError, pd.errors.ParserError):
        return []
    if not {"image_path", "label"}.issubset(frame.columns):
        return []
    frame = frame[["image_path", "label"]].copy()
    frame["label"] = frame["label"].astype(str)
    valid = frame["label"].str.fullmatch(r"[0-9]{5}") & frame["image_path"].ne("")
    frame = frame.loc[valid].reset_index(drop=True)
    if frame["image_path"].duplicated().any():
        raise ValueError("Validation split contains duplicate image paths.")

    annotations = _annotation_index(Path(tags_csv))
    examples: list[dict[str, Any]] = []
    for row in frame.itertuples(index=False):
        image_path = Path(row.image_path)
        if not image_path.is_file():
            continue
        name = image_path.name
        annotation = annotations.get(name)
        tags = None
        if annotation is not None:
            if annotation["label"] != row.label:
                raise ValueError(f"Validation tag label mismatch for {name}.")
            tags = annotation["tags"]
        if half_digit is not None:
            actual = tags.get("half_digit") if tags is not None else None
            if actual is not half_digit:
                continue
        examples.append(
            {
                "path": image_path.as_posix(),
                "name": name,
                "label": row.label,
                "split": "val",
                "tags": tags,
            }
        )
    if len(examples) <= limit:
        return examples
    if limit == 1:
        return [examples[(len(examples) - 1) // 2]]
    # Deterministic even sampling without reading or evaluating the official test split.
    indices = [round(i * (len(examples) - 1) / (limit - 1)) for i in range(limit)]
    return [examples[index] for index in indices]


def confirmed_half_digit_examples(
    *,
    limit: int = 120,
    split_csv: Path | str = "data/splits/val.csv",
    tags_csv: Path | str = TAG_PATH,
) -> list[dict[str, Any]]:
    """Return only validation images explicitly annotated ``half_digit=True``."""
    return validation_examples(limit=limit, half_digit=True, split_csv=split_csv, tags_csv=tags_csv)
