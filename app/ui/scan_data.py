"""Read-only image and session-record helpers for Smart Scan."""
# ruff: noqa: E501 -- the self-contained printable report template includes embedded CSS.

from __future__ import annotations

import base64
import csv
import io
import math
import uuid
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_IMAGE_PIXELS = 20_000_000
MAX_SESSION_READINGS = 30
TAG_COLUMNS = ("blur", "low_contrast", "glare", "dark", "half_digit")


def decode_rgb_image(data: bytes) -> np.ndarray:
    """Decode a bounded JPEG, PNG or BMP payload as an EXIF-corrected RGB array."""
    if not data:
        raise ValueError("The selected file is empty.")
    try:
        with Image.open(io.BytesIO(data)) as source:
            if source.format not in {"JPEG", "PNG", "BMP"}:
                raise ValueError("Use a JPEG, PNG or BMP image.")
            width, height = source.size
            if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                raise ValueError("This image is larger than the supported limit.")
            return np.asarray(ImageOps.exif_transpose(source).convert("RGB")).copy()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("The selected file is not a readable image.") from error


def crop_rgb_image(image: np.ndarray, left: int, top: int, width: int, height: int) -> np.ndarray:
    """Crop by percentage values, clamping the rectangle safely to the image."""
    if image.ndim != 3 or image.shape[2] != 3 or image.size == 0:
        raise ValueError("Cropping expects a non-empty RGB image.")
    values = (left, top, width, height)
    if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
        raise TypeError("Crop percentages must be integers.")
    if not (0 <= left < 100 and 0 <= top < 100 and 1 <= width <= 100 and 1 <= height <= 100):
        raise ValueError("Crop percentages are outside their valid ranges.")
    image_height, image_width = image.shape[:2]
    x0 = min(image_width - 1, image_width * left // 100)
    y0 = min(image_height - 1, image_height * top // 100)
    x1 = min(image_width, max(x0 + 1, image_width * (left + width) // 100))
    y1 = min(image_height, max(y0 + 1, image_height * (top + height) // 100))
    return image[y0:y1, x0:x1].copy()


def estimate_image_quality(image: np.ndarray) -> dict[str, float]:
    """Return explicitly heuristic luminance, contrast, and sharpness estimates."""
    if image.ndim != 3 or image.shape[2] != 3 or image.size == 0:
        raise ValueError("Quality estimates expect a non-empty RGB image.")
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    return {
        "brightness_mean": float(np.mean(gray)),
        "contrast_std": float(np.std(gray)),
        "sharpness_laplacian_variance": float(cv2.Laplacian(gray, cv2.CV_64F).var()),
    }


def validation_examples(limit: int = 36) -> list[dict[str, str]]:
    """Return existing examples from the validation split only, never the test split."""
    if limit < 1:
        raise ValueError("limit must be positive")
    csv_path = Path("data/splits/val.csv")
    if not csv_path.is_file():
        return []
    try:
        frame = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    except (OSError, pd.errors.ParserError, UnicodeError):
        return []
    if not {"image_path", "label"}.issubset(frame.columns):
        return []
    frame = frame[frame["label"].str.fullmatch(r"\d{5}")]
    stride = max(1, math.ceil(len(frame) / limit))
    selected = frame.iloc[::stride].head(limit)
    examples: list[dict[str, str]] = []
    for row in selected.itertuples(index=False):
        path = Path(row.image_path)
        if path.is_file():
            examples.append(
                {
                    "path": path.as_posix(),
                    "name": path.name,
                    "label": str(row.label),
                    "split": "val",
                }
            )
    return examples


def validation_difficulty_tags(
    name: str, label: str, csv_path: Path | str = "notebooks/data/tags.csv"
) -> dict[str, bool | None] | None:
    """Read tags only for an exact validation filename and verify its label.

    Blank ``half_digit`` values remain ``None`` and are never coerced to False.
    No annotation is returned for uploads or unmatched files.
    """
    path = Path(csv_path)
    if not path.is_file() or not name or not label.isdigit() or len(label) != 5:
        return None
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"name", "split", "label", *TAG_COLUMNS}.issubset(reader.fieldnames or []):
            return None
        matches = [row for row in reader if row.get("split") == "val" and row.get("name") == name]
    if len(matches) > 1:
        raise ValueError(f"Duplicate validation annotations found for {name}.")
    if not matches:
        return None
    row = matches[0]
    if row.get("label") != label:
        raise ValueError(f"Validation annotation label does not match the split for {name}.")
    result: dict[str, bool | None] = {}
    for key in TAG_COLUMNS:
        value = (row.get(key) or "").strip().lower()
        result[key] = True if value == "true" else False if value == "false" else None
    return result


def validate_five_digit_reading(value: str) -> str:
    """Validate a five-character reading without converting it to an integer."""
    if not isinstance(value, str) or len(value) != 5 or not value.isascii() or not value.isdigit():
        raise ValueError("A reading must contain exactly five digits.")
    return value


def make_passport(
    *,
    reading: str,
    scores: list[float],
    model_id: str,
    model_label: str,
    elapsed_ms: float,
    source_name: str,
    source_kind: str,
    original_data_uri: str,
    crop_data_uri: str,
    tags: dict[str, bool | None] | None = None,
) -> dict[str, Any]:
    """Create a traceable initial passport with separate prediction and final fields."""
    predicted = validate_five_digit_reading(reading)
    if len(scores) != 5 or any(
        not math.isfinite(float(score)) or not 0 <= float(score) <= 1 for score in scores
    ):
        raise ValueError("Exactly five finite per-digit scores between 0 and 1 are required.")
    if not math.isfinite(elapsed_ms) or elapsed_ms < 0:
        raise ValueError("Elapsed inference time must be finite and non-negative.")
    now = datetime.now().astimezone()
    return {
        "id": f"HZ-{now:%Y%m%d}-{uuid.uuid4().hex[:8].upper()}",
        "created_at": now.isoformat(timespec="seconds"),
        "prediction": predicted,
        "final_reading": None,
        "verification": "pending",
        "digit_scores": [float(score) for score in scores],
        "model_id": model_id,
        "model_label": model_label,
        "elapsed_ms": round(float(elapsed_ms), 1),
        "source_name": source_name,
        "source_kind": source_kind,
        "original_data_uri": original_data_uri,
        "crop_data_uri": crop_data_uri,
        "difficulty_tags": tags,
    }


def compact_image_data_uri(image: np.ndarray, max_edge: int = 1100) -> str:
    """JPEG-encode a bounded report/session preview as a data URI."""
    pil_image = Image.fromarray(image, mode="RGB")
    pil_image.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    pil_image.save(buffer, format="JPEG", quality=82, optimize=True)
    payload = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{payload}"


def passport_report_html(passport: dict[str, Any]) -> str:
    """Create a self-contained printable HTML report from an actual session result."""
    scores = "".join(
        f"<li><span>Digit {index}</span><strong>{float(score):.1%}</strong></li>"
        for index, score in enumerate(passport["digit_scores"], start=1)
    )
    final = passport.get("final_reading") or "Not verified"
    tags = passport.get("difficulty_tags")
    tag_rows = ""
    if tags is not None:
        values = ", ".join(
            f"{key}: {value if value is not None else 'unknown'}" for key, value in tags.items()
        )
        tag_rows = f"<h2>Validation example annotations</h2><p>{escape(values)}</p>"
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>HydroZero Reading Passport {escape(str(passport["id"]))}</title>
<style>
:root {{ color-scheme:light; font-family:Inter,'Segoe UI',Arial,sans-serif; color:#0A2E3A; }}
body {{ margin:0; padding:36px; background:#EEF6F8; }}
main {{ max-width:900px; margin:auto; padding:34px; border-radius:28px; background:#fff; box-shadow:0 16px 48px #0a2e3a18; }}
.brand {{ color:#0D7C8F; font-weight:800; letter-spacing:.08em; }} h1 {{ margin:8px 0; font-size:2rem; }}
.muted {{ color:#5D7B88; }} .reading {{ margin:20px 0; padding:20px; border-radius:18px; background:#0A2E3A; color:#fff; font:700 2.4rem ui-monospace,monospace; letter-spacing:.24em; text-align:center; }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }} img {{ width:100%; border-radius:14px; background:#EEF6F8; }}
ul {{ list-style:none; padding:0; }} li {{ display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid #e5eef0; }}
.meta {{ display:grid; grid-template-columns:1fr 1fr; gap:10px 20px; }} button {{ border:0; border-radius:999px; padding:12px 18px; color:white; background:#0D7C8F; cursor:pointer; }}
@media(max-width:650px) {{ body {{ padding:14px; }} main {{ padding:20px; }} .grid,.meta {{ grid-template-columns:1fr; }} }}
@media print {{ body {{ padding:0; background:white; }} main {{ box-shadow:none; }} button {{ display:none; }} }}
</style>
<main><div class="brand">HYDROZERO · READING PASSPORT</div><h1>Verified water meter reading</h1>
<p class="muted">Report ID {escape(str(passport["id"]))} · {escape(str(passport["created_at"]))}</p>
<div class="reading" aria-label="AI prediction">{escape(str(passport["prediction"]))}</div>
<div class="meta"><div><b>Final confirmed value</b><br>{escape(str(final))}</div>
<div><b>Verification</b><br>{escape(str(passport["verification"]).title())}</div>
<div><b>Model</b><br>{escape(str(passport["model_label"]))} ({escape(str(passport["model_id"]))})</div>
<div><b>Measured client inference time</b><br>{float(passport["elapsed_ms"]):.1f} ms</div>
<div><b>Source</b><br>{escape(str(passport["source_name"]))}</div>
<div><b>Scores</b><br>Raw model softmax scores; uncalibrated</div></div>
<h2>Digit scores</h2><ul>{scores}</ul>{tag_rows}
<div class="grid"><section><h2>Original image</h2><img src="{passport["original_data_uri"]}" alt="Original meter image"></section>
<section><h2>Submitted crop</h2><img src="{passport["crop_data_uri"]}" alt="Manually cropped meter display"></section></div>
<p class="muted">The report preserves the model proposal separately from human verification. Model scores are not calibrated probabilities of correctness.</p>
<button onclick="window.print()">Print / Save as PDF</button></main></html>"""
