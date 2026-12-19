"""Reproduce the frozen CNN V4 evaluation on the validation split only.

This script loads the existing checkpoint and preprocessing path. It does not train,
select, tune, or evaluate on the official test split. Difficulty tags are read from the
pinned Asmae branch commit (or from an explicitly supplied local CSV) without copying or
modifying that annotation artifact.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import yaml
from matplotlib.patches import FancyBboxPatch
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DEFAULT_CONFIG = Path("configs/cnn_multihead_strong_aspect_40ep.yaml")
DEFAULT_CHECKPOINT = Path("models/cnn_multihead_strong_aspect_40ep.pt")
DEFAULT_VALIDATION = Path("data/splits/val.csv")
TAG_COMMIT = "87ff44ec646f0b61ba38bfc90a695c83f6526d0c"
TAG_PATH = "notebooks/data/tags.csv"
TAG_SHA256 = "149e446b007f2c0cd589c0f91db5a75d7946a99f0f3ec1dde3efc4ac30e875fd"
CHECKPOINT_SHA256 = "875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222"
EXPECTED_VALIDATION_ROWS = 1680
RECORDED_EVOLUTION = [
    {
        "version": "V1",
        "height": 32,
        "width": 160,
        "epoch_budget": 15,
        "selected_epoch": 13,
        "exact_match_pct": 34.40,
    },
    {
        "version": "V2",
        "height": 32,
        "width": 160,
        "epoch_budget": 25,
        "selected_epoch": 21,
        "exact_match_pct": 47.20,
    },
    {
        "version": "V3",
        "height": 48,
        "width": 160,
        "epoch_budget": 25,
        "selected_epoch": 23,
        "exact_match_pct": 64.11,
    },
    {
        "version": "V4",
        "height": 48,
        "width": 160,
        "epoch_budget": 40,
        "selected_epoch": 37,
        "exact_match_pct": 79.88,
    },
]
PALETTE = {
    "ice": "#EEF6F8",
    "aqua": "#0D7C8F",
    "deep": "#0A2E3A",
    "blue": "#2D8EAE",
    "mint": "#3BA77A",
    "coral": "#E96F55",
    "muted": "#577784",
    "grid": "#C8DDE3",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def json_value(value: Any) -> Any:
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, Path):
        return value.as_posix()
    raise TypeError(f"Cannot serialize value of type {type(value).__name__}")


def save_figure(fig: plt.Figure, out_dir: Path, stem: str) -> None:
    fig.savefig(out_dir / f"{stem}.png", dpi=220, bbox_inches="tight", facecolor=PALETTE["ice"])
    svg_path = out_dir / f"{stem}.svg"
    fig.savefig(svg_path, bbox_inches="tight", facecolor=PALETTE["ice"])
    svg_lines = svg_path.read_text(encoding="utf-8").splitlines()
    with svg_path.open("w", encoding="utf-8", newline="\n") as svg_file:
        svg_file.write("\n".join(line.rstrip() for line in svg_lines) + "\n")
    plt.close(fig)


def load_annotations(tags_path: Path | None) -> tuple[pd.DataFrame, dict[str, str]]:
    if tags_path is not None:
        source = tags_path.resolve()
        raw = source.read_bytes()
        provenance = {
            "source_type": "explicit local read-only CSV",
            "path": str(source),
            "sha256": sha256_bytes(raw),
        }
    else:
        spec = f"{TAG_COMMIT}:{TAG_PATH}"
        result = subprocess.run(["git", "show", spec], cwd=ROOT, check=True, capture_output=True)
        raw = result.stdout
        digest = sha256_bytes(raw)
        if digest != TAG_SHA256:
            raise ValueError(
                f"Pinned difficulty annotation hash mismatch: expected {TAG_SHA256}, got {digest}"
            )
        provenance = {
            "source_type": "read-only Git object",
            "repository_ref": TAG_COMMIT,
            "path": TAG_PATH,
            "sha256": digest,
        }
    tags = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False)
    expected = {"name", "split", "label", "blur", "low_contrast", "glare", "dark", "half_digit"}
    missing = expected - set(tags.columns)
    if missing:
        raise ValueError(f"Difficulty annotation file is missing columns: {sorted(missing)}")
    return tags, provenance


def align_annotations(frame: pd.DataFrame, tags: pd.DataFrame) -> pd.DataFrame:
    val = frame.copy()
    val["filename"] = val["image_path"].map(lambda value: Path(value).name)
    val_tags = tags.loc[tags["split"].str.casefold().eq("val")].copy()
    if val_tags["name"].duplicated().any():
        raise ValueError("Validation annotations contain duplicate filenames.")
    merged = val.merge(
        val_tags,
        left_on="filename",
        right_on="name",
        how="left",
        validate="one_to_one",
        suffixes=("_split", "_tag"),
        indicator=True,
    )
    unmatched = merged["_merge"].ne("both")
    if unmatched.any():
        raise ValueError(f"{int(unmatched.sum())} validation images have no annotation row.")
    mismatch = merged["label_split"].ne(merged["label_tag"])
    if mismatch.any():
        samples = merged.loc[mismatch, "filename"].head(5).tolist()
        raise ValueError(
            f"{int(mismatch.sum())} difficulty labels disagree with split labels: {samples}"
        )
    return merged.drop(columns=["_merge"])


def calculate_group_metrics(rows: pd.DataFrame) -> dict[str, Any] | None:
    if rows.empty:
        return None
    from src.evaluation.metrics import compute_metrics

    label_column = "target" if "target" in rows else "label_split"
    refs = rows[label_column].astype(str).tolist()
    preds = rows["prediction"].astype(str).tolist()
    report = compute_metrics(refs, preds)
    return {
        "n": report.n,
        "exact_match": report.em,
        "digit_accuracy": report.acc_mean,
        "cer": report.cer,
    }


def difficulty_results(merged: pd.DataFrame) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for name in ("blur", "low_contrast", "glare", "dark", "half_digit"):
        normalized = merged[name].astype(str).str.strip().str.casefold()
        positives = normalized.isin({"true", "1", "1.0", "yes"})
        negatives = normalized.isin({"false", "0", "0.0", "no"})
        unknown = ~(positives | negatives)
        results[name] = {
            "tagged_positive": calculate_group_metrics(merged.loc[positives]),
            "tagged_negative": calculate_group_metrics(merged.loc[negatives]),
            "unknown_count": int(unknown.sum()),
            "annotation_values": dict(Counter(merged[name].astype(str).tolist())),
        }
    return results


def style_axis(ax: plt.Axes) -> None:
    ax.set_facecolor(PALETTE["ice"])
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(PALETTE["grid"])
    ax.tick_params(colors=PALETTE["muted"])
    ax.title.set_color(PALETTE["deep"])
    ax.xaxis.label.set_color(PALETTE["muted"])
    ax.yaxis.label.set_color(PALETTE["muted"])


def plot_architecture(out_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(15, 6.2))
    fig.patch.set_facecolor(PALETTE["ice"])
    ax.set_facecolor(PALETTE["ice"])
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, 6.0)
    ax.axis("off")
    ax.set_title(
        "CNN multi-head ResNet18 | implemented inference path",
        loc="left",
        fontsize=18,
        fontweight="bold",
        color=PALETTE["deep"],
        pad=20,
    )

    blocks = [
        (0.35, 4.05, 1.65, 1.05, "Input crop", "RGB | 48 x 160"),
        (2.4, 4.05, 2.4, 1.05, "ResNet18 backbone", "spatial feature map"),
        (5.2, 4.05, 2.1, 1.05, "Adaptive average pool", "grid output | 1 x 5"),
    ]
    for x, y, width, height, title, subtitle in blocks:
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                width,
                height,
                boxstyle="round,pad=0.06,rounding_size=0.16",
                facecolor="#D6ECF7",
                edgecolor=PALETTE["blue"],
                linewidth=1.7,
            )
        )
        ax.text(
            x + width / 2,
            y + 0.68,
            title,
            ha="center",
            va="center",
            fontsize=10.4,
            color=PALETTE["deep"],
            fontweight="bold",
        )
        ax.text(
            x + width / 2,
            y + 0.31,
            subtitle,
            ha="center",
            va="center",
            fontsize=9.2,
            color=PALETTE["muted"],
        )
    for x_start, x_end in ((2.0, 2.4), (4.8, 5.2)):
        ax.annotate(
            "",
            xy=(x_end, 4.57),
            xytext=(x_start, 4.57),
            arrowprops={"arrowstyle": "-|>", "lw": 1.8, "color": PALETTE["aqua"]},
        )

    head_xs = [7.35 + index * 1.31 for index in range(5)]
    ax.annotate(
        "",
        xy=(10.0, 3.47),
        xytext=(7.3, 3.47),
        arrowprops={"arrowstyle": "-|>", "lw": 1.8, "color": PALETTE["aqua"]},
    )
    ax.text(
        10.0,
        3.77,
        "Five position-specific feature vectors",
        ha="center",
        va="center",
        fontsize=10.2,
        color=PALETTE["muted"],
    )
    for index, x in enumerate(head_xs):
        ax.annotate(
            "",
            xy=(x + 0.51, 2.93),
            xytext=(x + 0.51, 3.4),
            arrowprops={"arrowstyle": "-|>", "lw": 1.0, "color": PALETTE["aqua"]},
        )
        ax.add_patch(
            FancyBboxPatch(
                (x, 2.03),
                1.02,
                0.9,
                boxstyle="round,pad=0.04,rounding_size=0.12",
                facecolor="#D3EFE3",
                edgecolor=PALETTE["mint"],
                linewidth=1.4,
            )
        )
        ax.text(
            x + 0.51,
            2.62,
            f"Digit {index + 1}",
            ha="center",
            va="center",
            fontsize=9.1,
            color=PALETTE["deep"],
            fontweight="bold",
        )
        ax.text(
            x + 0.51,
            2.29,
            "Linear | 10 logits",
            ha="center",
            va="center",
            fontsize=7.3,
            color=PALETTE["muted"],
        )

    branch_y = 1.58
    centers = [x + 0.51 for x in head_xs]
    for center in centers:
        ax.plot([center, center], [2.03, branch_y], color=PALETTE["grid"], linewidth=1.1)
    ax.plot([centers[0], centers[-1]], [branch_y, branch_y], color=PALETTE["grid"], linewidth=1.2)
    ax.annotate(
        "",
        xy=(10.0, 1.08),
        xytext=(10.0, branch_y),
        arrowprops={"arrowstyle": "-|>", "lw": 1.4, "color": PALETTE["coral"]},
    )
    ax.add_patch(
        FancyBboxPatch(
            (2.5, 0.32),
            10.5,
            0.74,
            boxstyle="round,pad=0.06,rounding_size=0.15",
            facecolor="#FFFFFF",
            edgecolor=PALETTE["aqua"],
            linewidth=1.4,
        )
    )
    ax.text(
        7.75,
        0.69,
        "Softmax / argmax -> raw five-digit string -> rollover consistency -> final reading",
        ha="center",
        va="center",
        fontsize=10,
        color=PALETTE["deep"],
        fontweight="bold",
    )
    fig.text(
        0.02,
        0.015,
        "Implementation: src/models/cnn_multihead.py and src/postprocessing/consistency.py. "
        "Diagram only; it is not an activation visualization.",
        fontsize=8.5,
        color=PALETTE["muted"],
    )
    save_figure(fig, out_dir, "architecture_cnn")


def plot_model_evolution(out_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(9.2, 5.8))
    fig.patch.set_facecolor(PALETTE["ice"])
    style_axis(ax)
    values = [row["exact_match_pct"] for row in RECORDED_EVOLUTION]
    colors = ["#A7D9E7", "#71BFD4", "#2D8EAE", PALETTE["aqua"]]
    bars = ax.bar(
        [row["version"] for row in RECORDED_EVOLUTION],
        values,
        color=colors,
        width=0.62,
        edgecolor="white",
        linewidth=1.3,
    )
    bars[-1].set_edgecolor(PALETTE["coral"])
    bars[-1].set_linewidth(2.4)
    ax.set_ylim(0, 92)
    ax.set_ylabel("Validation exact match (%)")
    ax.set_title("Recorded validation evolution", loc="left", fontsize=17, fontweight="bold")
    ax.grid(axis="y", color=PALETTE["grid"], linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)
    for bar, row, value in zip(bars, RECORDED_EVOLUTION, values, strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 2,
            f"{value:.2f}%\n{row['height']} x {row['width']} | {row['epoch_budget']} epochs",
            ha="center",
            va="bottom",
            fontsize=9,
            color=PALETTE["deep"],
        )
    fig.text(
        0.02,
        0.055,
        "+45.48 percentage points from V1 to V4",
        fontsize=9.2,
        color=PALETTE["aqua"],
        fontweight="bold",
    )
    fig.text(
        0.02,
        0.018,
        "Recorded aggregate summaries; raw V1-V3 epoch logs are unavailable. "
        "No training curve is inferred.",
        fontsize=8.2,
        color=PALETTE["muted"],
    )
    fig.subplots_adjust(bottom=0.19)
    save_figure(fig, out_dir, "model_evolution")


def plot_aspect_ratio(out_dir: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 5.2), gridspec_kw={"width_ratios": [0.9, 1.4]})
    fig.patch.set_facecolor(PALETTE["ice"])
    for ax in axes:
        ax.set_facecolor(PALETTE["ice"])
        ax.axis("off")
    axes[0].set_title(
        "Input geometry", loc="left", fontsize=15, color=PALETTE["deep"], fontweight="bold"
    )
    axes[0].add_patch(
        FancyBboxPatch(
            (0.10, 0.47),
            0.8,
            0.24,
            boxstyle="round,pad=0.02",
            transform=axes[0].transAxes,
            facecolor="white",
            edgecolor=PALETTE["aqua"],
            linewidth=2,
        )
    )
    axes[0].text(
        0.5,
        0.59,
        "source crop\n200 × 60",
        transform=axes[0].transAxes,
        ha="center",
        va="center",
        color=PALETTE["deep"],
        fontsize=11,
    )
    axes[0].text(
        0.5,
        0.34,
        "3.33:1 source ratio",
        transform=axes[0].transAxes,
        ha="center",
        color=PALETTE["muted"],
        fontsize=10,
    )
    axes[0].text(
        0.5,
        0.12,
        "V2 160 × 32 → 5:1\nV3 160 × 48 → 3.33:1",
        transform=axes[0].transAxes,
        ha="center",
        va="center",
        color=PALETTE["deep"],
        fontsize=10,
    )
    axes[1].set_title(
        "Documented 25-epoch validation runs",
        loc="left",
        fontsize=15,
        color=PALETTE["deep"],
        fontweight="bold",
    )
    vals = [47.20, 64.11]
    bars = axes[1].bar(
        ["V2 · 32×160", "V3 · 48×160"], vals, color=["#71BFD4", PALETTE["aqua"]], width=0.58
    )
    axes[1].set_ylim(0, 82)
    axes[1].set_ylabel("Validation exact match (%)")
    axes[1].grid(axis="y", color=PALETTE["grid"], linewidth=0.7)
    axes[1].set_axisbelow(True)
    for bar, val in zip(bars, vals, strict=True):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            val + 2,
            f"{val:.2f}%",
            ha="center",
            color=PALETTE["deep"],
            fontweight="bold",
        )
    axes[1].axis("on")
    style_axis(axes[1])
    fig.suptitle(
        "Aspect-preserving input comparison",
        x=0.04,
        ha="left",
        fontsize=18,
        color=PALETTE["deep"],
        fontweight="bold",
    )
    fig.text(
        0.02,
        0.012,
        "Recorded V2/V3 summaries have equal 25-epoch budgets; the comparison is "
        "descriptive and does not establish causality beyond the documented configurations.",
        fontsize=8.2,
        color=PALETTE["muted"],
    )
    save_figure(fig, out_dir, "aspect_ratio_comparison")


def plot_validation_results(
    frame: pd.DataFrame, metrics: dict[str, Any], difficulty: dict[str, Any], out_dir: Path
) -> None:
    # Each of the five wheel positions contributes one true/predicted digit pair.
    matrix = np.zeros((10, 10), dtype=np.int64)
    per_position_errors = np.zeros(5, dtype=np.int64)
    confusion: Counter[tuple[str, str]] = Counter()
    for row in frame.itertuples(index=False):
        for position, (actual, predicted) in enumerate(
            zip(row.target, row.prediction, strict=True)
        ):
            matrix[int(actual), int(predicted)] += 1
            if actual != predicted:
                per_position_errors[position] += 1
                confusion[(actual, predicted)] += 1

    fig, ax = plt.subplots(figsize=(8.5, 7))
    fig.patch.set_facecolor(PALETTE["ice"])
    im = ax.imshow(matrix, cmap="BuGn", interpolation="nearest")
    style_axis(ax)
    ax.set_xticks(range(10), labels=range(10))
    ax.set_yticks(range(10), labels=range(10))
    ax.set_xlabel("Predicted digit")
    ax.set_ylabel("Actual digit")
    ax.set_title(
        f"Validation digit confusion · {len(frame) * 5:,} digit positions",
        loc="left",
        fontsize=15,
        fontweight="bold",
    )
    threshold = matrix.max() * 0.58
    for actual in range(10):
        for predicted in range(10):
            if matrix[actual, predicted]:
                ax.text(
                    predicted,
                    actual,
                    f"{matrix[actual, predicted]:,}",
                    ha="center",
                    va="center",
                    fontsize=7.8,
                    color="white" if matrix[actual, predicted] > threshold else PALETTE["deep"],
                )
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="Count")
    fig.text(
        0.02,
        0.012,
        "Counts use postprocessed full-reading outputs; all 1,680 validation "
        "examples contribute five positions.",
        fontsize=8.2,
        color=PALETTE["muted"],
    )
    save_figure(fig, out_dir, "confusion_validation")

    position = metrics["postprocessed"]["per_position_accuracy"]
    vals = [100 * value for value in position]
    fig, ax = plt.subplots(figsize=(8.8, 4.9))
    fig.patch.set_facecolor(PALETTE["ice"])
    style_axis(ax)
    bars = ax.bar(
        ["1 · highest", "2", "3", "4", "5 · lowest"],
        vals,
        color=["#6BB7CF", "#54A8C5", "#3C98B8", "#25869F", PALETTE["coral"]],
        width=0.64,
    )
    ax.set_ylim(0, 118)
    ax.set_ylabel("Digit accuracy (%)")
    ax.set_title("Accuracy by wheel position", loc="left", fontsize=16, fontweight="bold")
    ax.grid(axis="y", color=PALETTE["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    for bar, value, count in zip(bars, vals, per_position_errors, strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 1.1,
            f"{value:.2f}%\n{int(count):,} errors",
            ha="center",
            va="bottom",
            fontsize=9,
            color=PALETTE["deep"],
        )
    fig.text(
        0.02,
        0.012,
        "One row per validation image; counts and accuracy use the postprocessed reading.",
        fontsize=8.2,
        color=PALETTE["muted"],
    )
    save_figure(fig, out_dir, "precision_position_validation")

    top = confusion.most_common(9)
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.1), gridspec_kw={"width_ratios": [1, 1.35]})
    fig.patch.set_facecolor(PALETTE["ice"])
    for ax in axes:
        style_axis(ax)
    axes[0].bar(range(1, 6), per_position_errors, color="#2D8EAE", width=0.62)
    axes[0].set_xticks(range(1, 6))
    axes[0].set_xlabel("Digit position")
    axes[0].set_ylabel("Incorrect digits")
    axes[0].set_title("Errors by position", loc="left", fontsize=13, fontweight="bold")
    axes[0].grid(axis="y", color=PALETTE["grid"], linewidth=0.7)
    axes[0].set_axisbelow(True)
    if top:
        labels = [f"{actual} → {predicted}" for (actual, predicted), _ in top]
        counts = [count for _, count in top]
        y = np.arange(len(top))
        axes[1].barh(y, counts, color=PALETTE["coral"], height=0.68)
        axes[1].set_yticks(y, labels=labels)
        axes[1].invert_yaxis()
        axes[1].set_xlabel("Incorrect digit occurrences")
        axes[1].set_title(
            "Most frequent actual → predicted pairs", loc="left", fontsize=13, fontweight="bold"
        )
        axes[1].grid(axis="x", color=PALETTE["grid"], linewidth=0.7)
        axes[1].set_axisbelow(True)
        for y_pos, count in zip(y, counts, strict=True):
            axes[1].text(
                count + 0.4, y_pos, str(count), va="center", fontsize=9, color=PALETTE["deep"]
            )
    fig.suptitle(
        "Genuine validation errors",
        x=0.04,
        ha="left",
        fontsize=17,
        color=PALETTE["deep"],
        fontweight="bold",
    )
    fig.text(
        0.02,
        0.012,
        "Aggregated from current checkpoint predictions; no dataset photographs are redistributed.",
        fontsize=8.2,
        color=PALETTE["muted"],
    )
    save_figure(fig, out_dir, "errors_validation")

    tags = list(difficulty)
    fig, ax = plt.subplots(figsize=(10, 5.8))
    fig.patch.set_facecolor(PALETTE["ice"])
    style_axis(ax)
    y_positions = np.arange(len(tags))
    for idx, name in enumerate(tags):
        positive = difficulty[name]["tagged_positive"]
        negative = difficulty[name]["tagged_negative"]
        if positive:
            ax.barh(
                idx + 0.16,
                positive["exact_match"] * 100,
                height=0.30,
                color=PALETTE["aqua"],
                label="Tag present" if idx == 0 else None,
            )
            ax.text(
                positive["exact_match"] * 100 + 1,
                idx + 0.16,
                f"{positive['exact_match'] * 100:.1f}% · n={positive['n']}",
                va="center",
                fontsize=8.5,
                color=PALETTE["deep"],
            )
        if negative:
            ax.barh(
                idx - 0.16,
                negative["exact_match"] * 100,
                height=0.30,
                color="#A7D9E7",
                label="Tag absent (known)" if idx == 0 else None,
            )
            ax.text(
                negative["exact_match"] * 100 + 1,
                idx - 0.16,
                f"{negative['exact_match'] * 100:.1f}% · n={negative['n']}",
                va="center",
                fontsize=8.5,
                color=PALETTE["deep"],
            )
    labels = []
    for tag in tags:
        unknown_count = difficulty[tag]["unknown_count"]
        suffix = f" · unknown {unknown_count}" if unknown_count else ""
        labels.append(f"{tag}{suffix}")
    ax.set_yticks(y_positions, labels=labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.set_xlabel("Exact reading match (%)")
    ax.set_title(
        "Validation performance by image annotation", loc="left", fontsize=16, fontweight="bold"
    )
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="x", color=PALETTE["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    fig.text(
        0.02,
        0.012,
        "Tags overlap. Empty half_digit labels stay unknown and are excluded from "
        "negative examples. Join verified by validation split, filename and label.",
        fontsize=8.2,
        color=PALETTE["muted"],
    )
    save_figure(fig, out_dir, "difficulty_analysis_validation")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--weights", type=Path, default=DEFAULT_CHECKPOINT)
    parser.add_argument("--validation-csv", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--out", type=Path, default=Path("experiments/cnn_multihead_v4"))
    parser.add_argument(
        "--tags",
        type=Path,
        help=(
            "Optional read-only copy of the pinned annotation CSV; by default "
            "git show reads its exact Git object."
        ),
    )
    parser.add_argument(
        "--figures-only",
        action="store_true",
        help=(
            "Regenerate figures from the already reproduced validation CSV and metrics; "
            "does not run validation inference."
        ),
    )
    args = parser.parse_args()
    config_path = (ROOT / args.config).resolve()
    checkpoint_path = (ROOT / args.weights).resolve()
    validation_path = (ROOT / args.validation_csv).resolve()
    out_dir = (ROOT / args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.figures_only:
        from publication_figures import generate_publication_figures

        print(json.dumps(generate_publication_figures(out_dir), indent=2, ensure_ascii=False))
        return

    if sha256_file(checkpoint_path) != CHECKPOINT_SHA256:
        raise ValueError("Checkpoint SHA-256 does not match the frozen V4 identity.")
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if config["model"].get("name") != "cnn_multihead" or tuple(config["data"]["image_size"]) != (
        48,
        160,
    ):
        raise ValueError(
            "The supplied configuration is not the frozen 48×160 CNN multi-head configuration."
        )
    if (
        config["model"].get("backbone") != "resnet18"
        or int(config["model"].get("n_digits", 0)) != 5
    ):
        raise ValueError(
            "The supplied model configuration does not match the frozen five-head ResNet18."
        )

    split_hash = sha256_file(validation_path)
    frame = pd.read_csv(validation_path, dtype={"label": str}, keep_default_na=False)
    if len(frame) != EXPECTED_VALIDATION_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_VALIDATION_ROWS} validation rows, found {len(frame)}."
        )
    if frame["image_path"].duplicated().any():
        raise ValueError("Validation split contains duplicate image paths.")
    if not frame["label"].map(lambda value: len(value) == 5 and value.isdigit()).all():
        raise ValueError("Validation split contains a reading that is not five digits.")
    missing = [value for value in frame["image_path"] if not (ROOT / value).is_file()]
    if missing:
        raise FileNotFoundError(f"Validation images missing ({len(missing)}), e.g. {missing[:3]}")

    from src.data.augmentations import eval_augmentations
    from src.data.dataset import MeterDataset
    from src.evaluation.metrics import compute_metrics
    from src.inference.pipeline import MeterReadingPipeline
    from src.postprocessing.confidence import global_confidence
    from src.postprocessing.consistency import apply_rollover_consistency
    from src.postprocessing.format import format_reading

    tags, tags_provenance = load_annotations(args.tags.resolve() if args.tags else None)
    merged = align_annotations(frame, tags)
    pipeline = MeterReadingPipeline.from_config(config, checkpoint_path)
    if not isinstance(pipeline.reader, torch.nn.Module):
        raise TypeError("Frozen CNN checkpoint did not create a PyTorch model.")
    device = torch.device("cpu")
    reader = pipeline.reader.to(device).eval()
    dataset = MeterDataset(
        validation_path, tuple(config["data"]["image_size"]), eval_augmentations()
    )
    if len(dataset) != len(frame):
        raise RuntimeError("Dataset adapter row count differs from the immutable validation CSV.")
    if dataset.frame["label"].astype(str).tolist() != frame["label"].astype(str).tolist():
        raise RuntimeError("Dataset adapter labels differ from the validation CSV labels.")
    loader = DataLoader(
        dataset,
        batch_size=int(config.get("evaluation", {}).get("batch_size", 64)),
        shuffle=False,
        num_workers=0,
    )

    rows: list[dict[str, Any]] = []
    for images, _labels, _digits in loader:
        with torch.inference_mode():
            logits = reader(images.to(device))
            probabilities = logits.softmax(dim=-1)
            scores, predicted_digits = probabilities.max(dim=-1)
        for raw_row, score_row in zip(predicted_digits.tolist(), scores.tolist(), strict=True):
            raw_text = format_reading("".join(str(int(digit)) for digit in raw_row))
            digit_scores = [float(score) for score in score_row]
            post_text = apply_rollover_consistency(raw_text, digit_scores)
            rows.append(
                {
                    "raw_prediction": raw_text,
                    "prediction": post_text,
                    "confidence": global_confidence(digit_scores),
                    **{
                        f"digit_{index + 1}_score": score
                        for index, score in enumerate(digit_scores)
                    },
                }
            )
    if len(rows) != len(frame):
        raise RuntimeError(f"Inference returned {len(rows)} rows for {len(frame)} inputs.")

    predictions = pd.DataFrame(rows)
    predictions.insert(0, "image_path", frame["image_path"].astype(str).tolist())
    predictions.insert(
        1, "filename", frame["image_path"].map(lambda value: Path(value).name).tolist()
    )
    predictions.insert(2, "target", frame["label"].astype(str).tolist())
    predictions.insert(3, "split", "val")
    # Add the verified labels and annotation columns without changing their unknown values.
    predictions = predictions.merge(
        merged[["filename", "blur", "low_contrast", "glare", "dark", "half_digit"]],
        on="filename",
        how="left",
        validate="one_to_one",
    )
    predictions.to_csv(out_dir / "predictions_validation.csv", index=False, lineterminator="\n")

    refs = predictions["target"].tolist()
    post_predictions = predictions["prediction"].tolist()
    raw_predictions = predictions["raw_prediction"].tolist()
    post = compute_metrics(refs, post_predictions)
    raw = compute_metrics(refs, raw_predictions)
    per_position = list(post.acc_per_position[5])
    exact = post.em
    recorded_em = 0.7988
    difficulty = difficulty_results(predictions)
    digit_confusion = np.zeros((10, 10), dtype=np.int64)
    position_errors = np.zeros(5, dtype=np.int64)
    pair_counts: Counter[tuple[str, str]] = Counter()
    for row in predictions.itertuples(index=False):
        for position, (actual_digit, predicted_digit) in enumerate(
            zip(row.target, row.prediction, strict=True)
        ):
            digit_confusion[int(actual_digit), int(predicted_digit)] += 1
            if actual_digit != predicted_digit:
                position_errors[position] += 1
                pair_counts[(actual_digit, predicted_digit)] += 1
    metrics = {
        "evaluation_kind": "newly reproduced validation evaluation",
        "split": "validation",
        "n_images": len(predictions),
        "n_digit_positions": len(predictions) * 5,
        "postprocessed": {
            "exact_match": post.em,
            "digit_accuracy": post.acc_mean,
            "cer": post.cer,
            "per_position_accuracy": per_position,
            "final_digit_accuracy": per_position[-1],
            "off_by_one": post.off_by_one,
            "invalid_format_rate": post.invalid_rate,
        },
        "raw_argmax": {
            "exact_match": raw.em,
            "digit_accuracy": raw.acc_mean,
            "cer": raw.cer,
            "per_position_accuracy": list(raw.acc_per_position[5]),
        },
        "rollover_postprocessing_changed_rows": int(
            predictions["raw_prediction"].ne(predictions["prediction"]).sum()
        ),
        "difficulty": difficulty,
        "error_analysis": {
            "incorrect_readings": int(predictions["target"].ne(predictions["prediction"]).sum()),
            "incorrect_digit_positions": int(position_errors.sum()),
            "incorrect_digits_by_position": position_errors.tolist(),
            "confusion_matrix_actual_rows_predicted_columns": digit_confusion.tolist(),
            "most_frequent_actual_to_predicted_pairs": [
                {"actual": actual_digit, "predicted": predicted_digit, "count": count}
                for (actual_digit, predicted_digit), count in pair_counts.most_common(10)
            ],
        },
        "recorded_historical_validation": {
            "exact_match": recorded_em,
            "exact_match_percent": 79.88,
            "source": "docs/cnn-multihead-aspect-ratio-results.md (recorded V4 summary)",
            "official_test_rerun": False,
        },
        "recorded_official_test": {
            "sample_count": 2000,
            "exact_match": 0.935,
            "digit_accuracy": 0.9858,
            "source": "previously recorded Colab result; not evaluated in this reproduction",
        },
        "comparison": {
            "exact_match_difference_percentage_points": (exact - recorded_em) * 100,
            "matches_recorded_after_rounding_to_2dp": round(exact * 100, 2) == 79.88,
        },
    }
    (out_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False, default=json_value) + "\n",
        encoding="utf-8",
    )

    evolution_frame = pd.DataFrame(RECORDED_EVOLUTION)
    evolution_frame["evidence"] = "recorded summary; V1–V3 raw training logs unavailable"
    evolution_frame["reproduced_v4_exact_match_pct"] = ""
    evolution_frame.loc[evolution_frame["version"].eq("V4"), "reproduced_v4_exact_match_pct"] = (
        f"{exact * 100:.4f}"
    )
    evolution_frame.to_csv(out_dir / "experiment_summary.csv", index=False, lineterminator="\n")

    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    source_manifest = json.loads((ROOT / "data/splits/manifest.json").read_text(encoding="utf-8"))
    normalized_split_sha = source_manifest.get("sha256", {}).get("val")
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "evaluation_kind": (
            "newly reproduced validation evaluation; not the missing original "
            "Colab prediction export"
        ),
        "official_test_evaluated": False,
        "training_or_tuning_performed": False,
        "command": (
            "PowerShell: .\\.venv-clean\\Scripts\\python.exe "
            "experiments\\cnn_multihead_v4\\reproduce_validation.py "
            "--config configs\\cnn_multihead_strong_aspect_40ep.yaml "
            "--weights models\\cnn_multihead_strong_aspect_40ep.pt "
            "--validation-csv data\\splits\\val.csv "
            "--out experiments\\cnn_multihead_v4"
        ),
        "runtime_environment_flags": {
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "NO_ALBUMENTATIONS_UPDATE": "1",
        },
        "validation_split": {
            "path": validation_path.relative_to(ROOT).as_posix(),
            "rows": len(frame),
            "sha256_raw_bytes": split_hash,
            "sha256_line_ending_normalized_from_existing_manifest": normalized_split_sha,
        },
        "checkpoint": {
            "path": checkpoint_path.relative_to(ROOT).as_posix(),
            "size_bytes": checkpoint_path.stat().st_size,
            "sha256": sha256_file(checkpoint_path),
            "embedded_epoch_zero_based": checkpoint.get("epoch"),
            "selected_epoch_one_based": int(checkpoint.get("epoch", -1)) + 1,
            "embedded_validation_exact_match": checkpoint.get("val_exact_match"),
            "selection_metric": checkpoint.get("selection_metric"),
            "architecture": "ResNet18 CNN multi-head, 5 independent 10-class digit heads",
            "input_size_height_width": list(config["data"]["image_size"]),
        },
        "configuration": {
            "path": config_path.relative_to(ROOT).as_posix(),
            "sha256": sha256_file(config_path),
        },
        "annotations": {
            **tags_provenance,
            "join_keys": ["split=val", "filename", "exact label equality"],
            "matched_rows": len(merged),
            "mismatched_labels": 0,
            "unknown_half_digit_rows": int(
                predictions["half_digit"].astype(str).str.strip().eq("").sum()
            ),
            "overlapping_tags_are_independent": True,
        },
        "preprocessing_and_inference": {
            "implementation": (
                "src.data.dataset.MeterDataset + "
                "src.data.augmentations.eval_augmentations + "
                "src.models.factory.build_reader"
            ),
            "postprocessing": "src.postprocessing.consistency.apply_rollover_consistency",
            "device": "cpu",
            "batch_size": int(config.get("evaluation", {}).get("batch_size", 64)),
        },
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "torch": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "matplotlib": matplotlib.__version__,
            "opencv": __import__("cv2").__version__,
        },
        "results": metrics["postprocessed"],
        "recorded_official_test": metrics["recorded_official_test"],
        "recorded_historical_comparison": metrics["comparison"],
        "reproduction_script": {
            "path": Path(__file__).resolve().relative_to(ROOT).as_posix(),
            "sha256": sha256_file(Path(__file__).resolve()),
        },
        "generated_artifacts": {
            path.name: sha256_file(path)
            for path in sorted(out_dir.iterdir())
            if path.is_file() and path.name != "evaluation_manifest.json"
        },
        "prohibited_actions_not_performed": [
            "training",
            "fine-tuning",
            "threshold tuning",
            "official test evaluation",
        ],
    }
    (out_dir / "evaluation_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, default=json_value) + "\n",
        encoding="utf-8",
    )
    from publication_figures import generate_publication_figures

    figure_result = generate_publication_figures(out_dir)
    print(
        json.dumps(
            {
                "metrics": metrics["postprocessed"],
                "raw": metrics["raw_argmax"],
                "comparison": metrics["comparison"],
                "figure_refinement": {
                    "figure_files": figure_result["figures"],
                    "architecture_probe": figure_result["architecture_probe"],
                },
                "out": out_dir.relative_to(ROOT).as_posix(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
