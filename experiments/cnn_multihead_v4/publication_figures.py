"""Generate publication figures from the committed validation artifacts only.

This module never predicts, trains, tunes, or reads the official test split. The only
model execution is a single zero-valued shape probe used to verify the architecture
diagram against the frozen checkpoint. All result plots are derived from the committed
validation prediction CSV and its metrics/annotation columns.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import textwrap
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import yaml
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = ROOT / "experiments/cnn_multihead_v4"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
CHECKPOINT_SHA256 = "875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222"
PALETTE = {
    "navy": "#0A2E3A",
    "teal": "#0D7C8F",
    "aqua": "#75BFD3",
    "soft": "#E2F1F6",
    "coral": "#E87862",
    "white": "#FFFFFF",
    "mint": "#3BA77A",
    "muted": "#52717A",
    "grid": "#C4DCE2",
    "blue": "#398EAA",
}
STYLES = {
    "clear": {"background": PALETTE["soft"], "panel": PALETTE["white"]},
    "print": {"background": PALETTE["white"], "panel": PALETTE["white"]},
}
TEXT: dict[str, dict[str, str]] = {
    "en": {
        "model": "CNN Multi-head ResNet18 (V4)",
        "arch_title": "Implemented architecture and tensor flow",
        "arch_caption": (
            "Figure 1. Diagram of implemented tensor operations; not an image explanation. "
            "Source: src/models/cnn_multihead.py, src/data/dataset.py, "
            "src/postprocessing/consistency.py."
        ),
        "crop": "Five-digit RGB crop",
        "resize": "Resize + scale + normalize",
        "backbone": "ResNet18 backbone",
        "stem": "Conv stem + max-pool",
        "pool": "Adaptive average pool",
        "split": "Split across width",
        "head": "Independent linear head",
        "classify": "10 logits → softmax → argmax",
        "concat": "Concatenate 5 predicted digits",
        "format": "Five-character string; preserve leading zeros",
        "rollover": "Rollover consistency postprocessing",
        "final": "Final formatted reading",
        "evolution_title": "Recorded validation evolution",
        "evolution_sub": "Four historical aggregate results; no epoch curves inferred",
        "evolution_caption": (
            "Figure 2. Recorded validation exact match. V4 is the frozen final checkpoint "
            "selected at epoch 37 from a 40-epoch budget. V1–V3 raw logs are unavailable."
        ),
        "aspect_title": "Aspect-Preserving input comparison",
        "aspect_caption": (
            "Figure 3. H × W geometry and recorded validation summaries. Both runs had a "
            "25-epoch budget; other conditions have not been verified identical, so this "
            "descriptive comparison does not establish causality."
        ),
        "geometry": "Input geometry (schematic; not dataset imagery or prediction)",
        "count_title": "Validation digit confusion — absolute counts",
        "norm_title": "Validation digit confusion — row-normalized",
        "off_title": "Validation digit confusions — within-row error share",
        "actual": "Actual digit (row support shown)",
        "predicted": "Predicted digit",
        "support": "Support",
        "count": "Count",
        "row_pct": "Predictions within actual-digit row (%)",
        "error_pct": "Share of that actual digit's errors (%)",
        "conf_caption": (
            "Figure 4. Rows are actual digits, columns are postprocessed predictions. "
            "Counts cover all 8,400 validation digit positions."
        ),
        "normalized_caption": (
            "Figure 5. Each actual-digit row sums to 100%; support is shown on the vertical axis. "
            "Values use postprocessed validation predictions."
        ),
        "off_caption": (
            "Supplementary Figure S1. Correct diagonal predictions are excluded; each row shows "
            "the distribution of errors for one actual digit."
        ),
        "position_title": "Accuracy by digit position",
        "position_caption": (
            "Figure 6. D5 is the rightmost digit and least accurate position. It contributes "
            "230/431 (53.36%) of incorrect digit positions in this validation set; this does "
            "not attribute every error to wheel transitions."
        ),
        "digit_acc": "Digit accuracy (%)",
        "errors": "Errors",
        "rightmost": "Rightmost digit",
        "d5_callout": "D5: rightmost and least accurate",
        "error_title": "Validation error profile",
        "error_dist": "Incorrect digit positions per reading",
        "readings": "Validation readings",
        "positions": "Incorrect digit positions",
        "pair_title": "Most frequent actual → predicted errors",
        "error_caption": (
            "Figure 7. 1,342 fully correct readings; 338 incorrect readings; 431 incorrect "
            "digit positions across 8,400 positions. All bars use predictions_validation.csv."
        ),
        "difficulty_title": "Descriptive validation results by annotation",
        "difficulty_caption": (
            "Figure 8. Points are subgroup exact-match rates with nominal binomial Wilson 95% "
            "intervals. Tags can overlap; comparisons are descriptive, not causal. Unknown "
            "half_digit labels remain unknown, not negative."
        ),
        "tag_present": "Tag present",
        "tag_absent": "Tag absent (known)",
        "overall": "Overall validation exact match",
        "difference": "Present − absent (pp)",
        "unknown": "unknown",
        "coverage_title": "Half-digit annotation coverage and D5 errors",
        "coverage": "Annotation coverage (n)",
        "d5_error_rate": "D5 error rate (%)",
        "half_true": "Confirmed half-digit",
        "half_false": "Confirmed not half-digit",
        "half_unknown": "Unknown annotation",
        "coverage_caption": (
            "Figure 9. Annotation coverage: 59 true, 41 false, 1,580 unknown. D5-error rates "
            "and nominal Wilson intervals are descriptive subgroup associations, not causal "
            "evidence."
        ),
        "summary_title": "Evaluation summary by protocol",
        "validation": "Newly reproduced validation",
        "official_test": "Previously recorded official test",
        "exact": "Exact match",
        "cer": "Character error rate (lower is better)",
        "summary_caption": (
            "Figure 10. Validation was reproduced locally from the frozen checkpoint. Official "
            "test values are prior Colab records only and were not rerun. The 13.62 pp gap is "
            "descriptive; the prior integrity audit found no shared paths or exact decoded-image "
            "duplicates, but does not rule out all leakage or distribution differences. Rollover "
            "postprocessing changed zero validation readings."
        ),
        "sample": "images",
        "original_crop": "Original crop",
        "geometry_convention": "H × W convention",
        "epochs": "epochs",
        "selected_epoch_label": "selected",
        "reproduced_status": "reproduced",
        "recorded_status": "recorded only",
        "digit_accuracy_short": "Digit accuracy",
        "accuracy_axis": "Accuracy (%)",
        "cer_short": "CER",
        "gain": "Gain",
        "total_gain": "Total V1 → V4 gain: +45.48 percentage points",
        "frozen": "Frozen checkpoint · selected epoch 37 / budget 40",
        "v2v3": "V2 → V3: +16.91 pp",
        "difference_exact": "Official-test minus validation exact match: +13.62 pp",
    },
    "fr": {
        "model": "CNN Multi-head ResNet18 (V4)",
        "arch_title": "Architecture implémentée et flux des tenseurs",
        "arch_caption": (
            "Figure 1. Diagramme des opérations réellement implémentées; ce n’est pas une "
            "explication d’image. Sources : src/models/cnn_multihead.py, src/data/dataset.py "
            "et src/postprocessing/consistency.py."
        ),
        "crop": "Recadrage RGB à cinq chiffres",
        "resize": "Redimensionnement + échelle + normalisation",
        "backbone": "Backbone ResNet18",
        "stem": "Convolutions initiales + max-pooling",
        "pool": "Pooling moyen adaptatif",
        "split": "Séparation sur la largeur",
        "head": "Tête linéaire indépendante",
        "classify": "10 logits → softmax → argmax",
        "concat": "Concaténer les 5 chiffres prédits",
        "format": "Chaîne de cinq caractères; conserver les zéros initiaux",
        "rollover": "Post-traitement de cohérence des transitions",
        "final": "Lecture finale formatée",
        "evolution_title": "Évolution enregistrée sur la validation",
        "evolution_sub": (
            "Quatre résultats agrégés historiques; aucune courbe d’époques reconstruite"
        ),
        "evolution_caption": (
            "Figure 2. Exactitude intégrale de validation enregistrée. V4 est le checkpoint "
            "final gelé, sélectionné à l’époque 37 sur un budget de 40. Les journaux bruts "
            "V1–V3 sont indisponibles."
        ),
        "aspect_title": "Comparaison des entrées préservant le ratio",
        "aspect_caption": (
            "Figure 3. Géométrie H × W et résultats de validation enregistrés. Les deux "
            "entraînements avaient un budget de 25 époques; les autres conditions ne sont pas "
            "vérifiées comme identiques. Cette comparaison descriptive n’établit pas de causalité."
        ),
        "geometry": "Géométrie d’entrée (schéma; ni image du jeu ni prédiction)",
        "count_title": "Confusion des chiffres en validation — nombres absolus",
        "norm_title": "Confusion des chiffres en validation — normalisée par ligne",
        "off_title": "Confusions en validation — part des erreurs par ligne",
        "actual": "Chiffre réel (support indiqué)",
        "predicted": "Chiffre prédit",
        "support": "Support",
        "count": "Nombre",
        "row_pct": "Prédictions dans la ligne (%)",
        "error_pct": "Part des erreurs du chiffre réel (%)",
        "conf_caption": (
            "Figure 4. Lignes : chiffres réels; colonnes : prédictions post-traitées. Les nombres "
            "couvrent les 8 400 positions de validation."
        ),
        "normalized_caption": (
            "Figure 5. Chaque ligne de chiffre réel totalise 100 %; le support figure sur l’axe "
            "vertical. Valeurs calculées sur les prédictions post-traitées."
        ),
        "off_caption": (
            "Figure supplémentaire S1. La diagonale correcte est exclue; chaque ligne répartit "
            "les erreurs d’un chiffre réel."
        ),
        "position_title": "Exactitude par position du chiffre",
        "position_caption": (
            "Figure 6. D5 est le chiffre le plus à droite et la position la moins exacte. Il "
            "représente 230/431 (53,36 %) des erreurs de chiffre de cette validation; cela "
            "n’attribue pas chaque erreur aux transitions mécaniques."
        ),
        "digit_acc": "Exactitude des chiffres (%)",
        "errors": "Erreurs",
        "rightmost": "Chiffre le plus à droite",
        "d5_callout": "D5 : position la plus à droite et la moins exacte",
        "error_title": "Profil des erreurs de validation",
        "error_dist": "Positions erronées par lecture",
        "readings": "Lectures de validation",
        "positions": "Positions de chiffres erronées",
        "pair_title": "Erreurs réelles → prédites les plus fréquentes",
        "error_caption": (
            "1 342 lectures entièrement correctes; 338 lectures incorrectes; 431 positions "
            "erronées sur 8 400. Toutes les barres proviennent de predictions_validation.csv."
        ),
        "difficulty_title": "Résultats descriptifs selon les annotations",
        "difficulty_caption": (
            "Figure 8. Les points indiquent l’exactitude intégrale et des intervalles de Wilson "
            "binomiaux nominaux à 95 %. Les tags peuvent se chevaucher; la comparaison est "
            "descriptive, non causale. Les half_digit inconnus restent inconnus."
        ),
        "tag_present": "Tag présent",
        "tag_absent": "Tag absent (connu)",
        "overall": "Exactitude globale de validation",
        "difference": "Présent − absent (points)",
        "unknown": "inconnu",
        "coverage_title": "Couverture half-digit et erreurs D5",
        "coverage": "Couverture des annotations (n)",
        "d5_error_rate": "Taux d’erreur D5 (%)",
        "half_true": "Half-digit confirmé",
        "half_false": "Pas de half-digit confirmé",
        "half_unknown": "Annotation inconnue",
        "coverage_caption": (
            "Figure 9. Couverture : 59 vrais, 41 faux, 1 580 inconnus. Taux d’erreur D5 et "
            "intervalles de Wilson nominaux sont des associations descriptives, non des preuves "
            "causales."
        ),
        "summary_title": "Résumé des résultats par protocole",
        "validation": "Validation nouvellement reproduite",
        "official_test": "Test officiel enregistré antérieurement",
        "exact": "Exactitude intégrale",
        "cer": "Taux d’erreur caractère (plus bas = mieux)",
        "summary_caption": (
            "Figure 10. La validation a été reproduite localement avec le checkpoint gelé. Les "
            "valeurs du test officiel proviennent uniquement des résultats Colab antérieurs; "
            "aucune nouvelle évaluation n’a été faite. L’écart de 13,62 points est descriptif. "
            "L’audit antérieur n’a trouvé ni chemins partagés ni doublons d’images décodées "
            "exactes, sans exclure tout risque de fuite ou toute différence de distribution. Le "
            "post-traitement rollover a modifié zéro lecture de validation."
        ),
        "sample": "images",
        "original_crop": "Recadrage original",
        "geometry_convention": "Convention H × W",
        "epochs": "époques",
        "selected_epoch_label": "époque sélectionnée",
        "reproduced_status": "reproduite",
        "recorded_status": "enregistré uniquement",
        "digit_accuracy_short": "Chiffres exacts",
        "accuracy_axis": "Exactitude (%)",
        "cer_short": "TCE",
        "gain": "Gain",
        "total_gain": "Gain total V1 → V4 : +45,48 points de pourcentage",
        "frozen": "Checkpoint gelé · époque sélectionnée 37 / budget 40",
        "v2v3": "V2 → V3 : +16,91 points de pourcentage",
        "difference_exact": "Test officiel moins validation : +13,62 points",
    },
}


def format_number(value: float, lang: str, decimals: int = 2, signed: bool = False) -> str:
    rendered = f"{value:+,.{decimals}f}" if signed else f"{value:,.{decimals}f}"
    if lang == "fr":
        return rendered.replace(",", "\u202f").replace(".", ",")
    return rendered


def format_count(value: int, lang: str) -> str:
    rendered = f"{value:,}"
    return rendered.replace(",", "\u202f") if lang == "fr" else rendered


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def trim_svg(path: Path) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")


def style_axis(ax: plt.Axes, theme: str) -> None:
    ax.set_facecolor(STYLES[theme]["panel"])
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(PALETTE["grid"])
    ax.tick_params(colors=PALETTE["muted"], labelsize=9)
    ax.xaxis.label.set_color(PALETTE["muted"])
    ax.yaxis.label.set_color(PALETTE["muted"])
    ax.title.set_color(PALETTE["navy"])


def new_figure(theme: str, figsize: tuple[float, float]) -> tuple[plt.Figure, Any]:
    fig, ax = plt.subplots(figsize=figsize)
    fig.patch.set_facecolor(STYLES[theme]["background"])
    ax.set_facecolor(STYLES[theme]["panel"])
    fig.subplots_adjust(left=0.12, right=0.96, bottom=0.19, top=0.84)
    return fig, ax


def add_caption(fig: plt.Figure, caption: str, fontsize: float = 7.6, width: int = 165) -> None:
    wrapped = textwrap.fill(caption, width=width)
    line_count = wrapped.count("\n") + 1
    needed_bottom = min(0.30, 0.13 + 0.045 * (line_count - 1))
    fig.subplots_adjust(bottom=max(fig.subplotpars.bottom, needed_bottom))
    fig.text(0.015, 0.012, wrapped, fontsize=fontsize, color=PALETTE["muted"], va="bottom")


def save_figure(fig: plt.Figure, out_dir: Path, stem: str, theme: str) -> list[str]:
    face = STYLES[theme]["background"]
    png_path = out_dir / f"{stem}.png"
    svg_path = out_dir / f"{stem}.svg"
    fig.savefig(png_path, dpi=300, bbox_inches="tight", facecolor=face)
    fig.savefig(svg_path, bbox_inches="tight", facecolor=face)
    trim_svg(svg_path)
    plt.close(fig)
    return [png_path.name, svg_path.name]


def variants(stem: str, lang: str, theme: str) -> str:
    suffix = (
        ""
        if lang == "en" and theme == "clear"
        else (
            "_fr"
            if lang == "fr" and theme == "clear"
            else "_print"
            if lang == "en"
            else "_fr_print"
        )
    )
    return f"{stem}{suffix}"


def finish(fig: plt.Figure, out_dir: Path, stem: str, lang: str, theme: str) -> list[str]:
    return save_figure(fig, out_dir, variants(stem, lang, theme), theme)


def measure_architecture(config: dict[str, Any], checkpoint: Path) -> dict[str, Any]:
    if sha256(checkpoint) != CHECKPOINT_SHA256:
        raise ValueError(
            "Frozen checkpoint hash mismatch; refusing architecture figure generation."
        )
    from src.inference.pipeline import MeterReadingPipeline

    pipeline = MeterReadingPipeline.from_config(config, checkpoint)
    reader = pipeline.reader
    if reader.__class__.__name__ != "CNNMultiHeadReader":
        raise TypeError(f"Expected CNNMultiHeadReader, got {reader.__class__.__name__}.")
    size = tuple(config["data"]["image_size"])
    if size != (48, 160):
        raise ValueError(f"Frozen model input must be 48×160, got {size}.")
    if len(reader.heads) != 5 or any(head.out_features != 10 for head in reader.heads):
        raise ValueError("Loaded checkpoint does not expose five independent ten-class heads.")

    backbone = reader.backbone
    stage_names = ["conv1", "maxpool", "layer1", "layer2", "layer3", "layer4"]
    missing = [name for name in stage_names if not hasattr(backbone, name)]
    if missing:
        raise ValueError(f"Loaded backbone is missing expected ResNet18 stages: {missing}.")
    observed: dict[str, tuple[int, ...]] = {}
    handles = []
    for name in stage_names:
        module = getattr(backbone, name)
        handles.append(
            module.register_forward_hook(
                lambda _module, _inputs, output, key=name: observed.__setitem__(
                    key, tuple(int(part) for part in output.shape)
                )
            )
        )
    dummy = torch.zeros(1, 3, *size, dtype=torch.float32)
    reader.eval()
    with torch.inference_mode():
        logits = reader(dummy)
    for handle in handles:
        handle.remove()
    if tuple(logits.shape) != (1, 5, 10):
        raise ValueError(f"Loaded model returned unexpected logits shape {tuple(logits.shape)}.")
    final_map = observed["layer4"]
    pooled = torch.nn.functional.adaptive_avg_pool2d(torch.zeros(final_map), (1, 5))
    position_features = pooled.squeeze(2).transpose(1, 2)
    if tuple(pooled.shape) != (1, final_map[1], 1, 5) or tuple(position_features.shape) != (
        1,
        5,
        final_map[1],
    ):
        raise ValueError("Adaptive pooling dimensions do not match five position features.")
    mean = [float(value) for value in reader._input_mean.flatten().tolist()]
    std = [float(value) for value in reader._input_std.flatten().tolist()]
    return {
        "model_display_name": "CNN Multi-head ResNet18 (V4)",
        "checkpoint_sha256": sha256(checkpoint),
        "input_nchw": [1, 3, *size],
        "stages_nchw": {key: list(observed[key]) for key in stage_names},
        "adaptive_pool_nchw": list(pooled.shape),
        "position_features_npc": list(position_features.shape),
        "logits_npc": list(logits.shape),
        "head_count": len(reader.heads),
        "classes_per_head": [head.out_features for head in reader.heads],
        "input_normalization": {
            "enabled": bool(reader.normalize_input),
            "mean_rgb": mean,
            "std_rgb": std,
        },
    }


def draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    color: str,
    edge: str,
    title_size: float = 9,
    sub_size: float = 7.4,
) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.04,rounding_size=0.13",
            facecolor=color,
            edgecolor=edge,
            linewidth=1.4,
        )
    )
    ax.text(
        x + w / 2,
        y + h * 0.65,
        title,
        ha="center",
        va="center",
        fontsize=title_size,
        color=PALETTE["navy"],
        fontweight="bold",
        wrap=True,
    )
    ax.text(
        x + w / 2,
        y + h * 0.28,
        subtitle,
        ha="center",
        va="center",
        fontsize=sub_size,
        color=PALETTE["muted"],
        wrap=True,
    )


def architecture_figure(out_dir: Path, lang: str, theme: str, shapes: dict[str, Any]) -> list[str]:
    t = TEXT[lang]
    fig, ax = new_figure(theme, (19.5, 8.4))
    ax.set_xlim(0, 19.5)
    ax.set_ylim(0, 9.0)
    ax.axis("off")
    fig.suptitle(
        f"Figure 1 · {t['model']} — {t['arch_title']}",
        x=0.035,
        ha="left",
        fontsize=17,
        color=PALETTE["navy"],
        fontweight="bold",
    )
    stage_dims = shapes["stages_nchw"]
    stages = [
        (
            0.25,
            1.55,
            t["crop"] if lang == "en" else "Recadrage RGB",
            "RGB · source crop H×W" if lang == "en" else "RGB · crop source H×W",
            PALETTE["soft"],
            PALETTE["teal"],
        ),
        (
            2.05,
            1.95,
            "Resize + normalize" if lang == "en" else "Redim. + norm.",
            "H×W 48×160 · float /255\nImageNet mean/std",
            "#D6ECF7",
            PALETTE["teal"],
        ),
        (
            4.20,
            1.45,
            "Conv stem /\nmax-pool" if lang == "en" else "Conv. initiales /\nmax-pool",
            f"conv1 {stage_dims['conv1'][1:]}\nmax-pool {stage_dims['maxpool'][1:]}",
            "#D6ECF7",
            PALETTE["blue"],
        ),
        (
            5.85,
            1.30,
            "Residual stage 1" if lang == "en" else "Étape 1",
            (
                f"2 residual blocks\n{stage_dims['layer1'][1:]}"
                if lang == "en"
                else f"2 blocs résid.\n{stage_dims['layer1'][1:]}"
            ),
            "#E2F1F6",
            PALETTE["blue"],
        ),
        (
            7.35,
            1.30,
            "Residual stage 2" if lang == "en" else "Étape 2",
            (
                f"2 residual blocks\n{stage_dims['layer2'][1:]}"
                if lang == "en"
                else f"2 blocs résid.\n{stage_dims['layer2'][1:]}"
            ),
            "#E2F1F6",
            PALETTE["blue"],
        ),
        (
            8.85,
            1.30,
            "Residual stage 3" if lang == "en" else "Étape 3",
            (
                f"2 residual blocks\n{stage_dims['layer3'][1:]}"
                if lang == "en"
                else f"2 blocs résid.\n{stage_dims['layer3'][1:]}"
            ),
            "#E2F1F6",
            PALETTE["blue"],
        ),
        (
            10.35,
            1.30,
            "Residual stage 4" if lang == "en" else "Étape 4",
            (
                f"2 residual blocks\n{stage_dims['layer4'][1:]}"
                if lang == "en"
                else f"2 blocs résid.\n{stage_dims['layer4'][1:]}"
            ),
            "#D6ECF7",
            PALETTE["teal"],
        ),
        (
            11.85,
            1.50,
            "Adaptive avg.\npooling" if lang == "en" else "Pool. moy.\nadaptatif",
            f"[B,C,1,5]\n{shapes['adaptive_pool_nchw'][1:]}",
            "#D3EFE3",
            PALETTE["mint"],
        ),
        (
            13.55,
            1.75,
            t["split"] if lang == "en" else "Répartition positions",
            "[B,5,512] · five position vectors"
            if lang == "en"
            else "[B,5,512] · cinq vecteurs-position",
            "#D3EFE3",
            PALETTE["mint"],
        ),
    ]
    y, h = 6.95, 1.18
    for x, w, title, subtitle, color, edge in stages:
        draw_box(ax, x, y, w, h, title, subtitle, color, edge, 7.1, 6.0)
    backbone_label = "ResNet18 backbone" if lang == "en" else "Backbone ResNet18"
    ax.plot([4.2, 6.3], [8.42, 8.42], color=PALETTE["teal"], lw=1.0)
    ax.plot([9.55, 11.65], [8.42, 8.42], color=PALETTE["teal"], lw=1.0)
    ax.text(
        7.92,
        8.42,
        backbone_label,
        ha="center",
        va="center",
        fontsize=8.0,
        color=PALETTE["navy"],
        fontweight="bold",
        bbox={"facecolor": STYLES[theme]["background"], "edgecolor": "none", "pad": 2},
    )
    for first, second in zip(stages[:-1], stages[1:], strict=True):
        x0, w0 = first[0], first[1]
        x1 = second[0]
        ax.annotate(
            "",
            xy=(x1 - 0.03, y + h / 2),
            xytext=(x0 + w0 + 0.02, y + h / 2),
            arrowprops={"arrowstyle": "-|>", "color": PALETTE["teal"], "lw": 1.5},
        )
    norm = shapes["input_normalization"]
    ax.text(
        2.05,
        6.63,
        (
            f"Actual RGB mean={np.round(norm['mean_rgb'], 3).tolist()} · "
            f"std={np.round(norm['std_rgb'], 3).tolist()}"
        ),
        ha="left",
        va="top",
        fontsize=7.2,
        color=PALETTE["muted"],
    )
    # Fan-out starts at the split box's lower edge, runs through a visible bus, and has
    # one arrow into each position vector. The arrows therefore have explicit endpoints.
    centers = np.linspace(1.8, 17.7, 5)
    bus_y = 5.93
    split_center = stages[-1][0] + stages[-1][1] / 2
    ax.plot([split_center, split_center], [y, bus_y], color=PALETTE["teal"], lw=1.5)
    ax.plot([centers[0], centers[-1]], [bus_y, bus_y], color=PALETTE["teal"], lw=1.5)
    for index, center in enumerate(centers, 1):
        ax.annotate(
            "",
            xy=(center, 5.14),
            xytext=(center, bus_y),
            arrowprops={"arrowstyle": "-|>", "color": PALETTE["teal"], "lw": 1.3},
        )
        draw_box(
            ax,
            center - 1.35,
            4.48,
            2.7,
            0.62,
            f"Position {index} feature vector"
            if lang == "en"
            else f"Vecteur position {index}",
            "[B, 512]",
            "#E2F1F6",
            PALETTE["blue"],
            8.6,
            7.5,
        )
        ax.annotate(
            "",
            xy=(center, 3.93),
            xytext=(center, 4.46),
            arrowprops={"arrowstyle": "-|>", "color": PALETTE["teal"], "lw": 1.2},
        )
        draw_box(
            ax,
            center - 1.48,
            2.75,
            2.96,
            1.15,
            f"{t['head']} {index}" if lang == "en" else f"Tête indépendante {index}",
            "10 classes [B,10] → softmax → argmax",
            "#D3EFE3",
            PALETTE["mint"],
            8.8,
            7.4,
        )
    # Explicit fan-in from all five head outputs to the stacked logits and reading.
    join_y = 2.32
    ax.plot([centers[0], centers[-1]], [join_y, join_y], color=PALETTE["coral"], lw=1.3)
    for center in centers:
        ax.plot([center, center], [2.75, join_y], color=PALETTE["coral"], lw=1.1)
    flow = [
        (
            0.45,
            4.0,
            "Stacked model logits" if lang == "en" else "Logits empilés du modèle",
            "[B,5,10] → per-head softmax / argmax" if lang == "en" else
            "[B,5,10] → softmax / argmax par tête",
            "#FBE7C2",
            PALETTE["coral"],
        ),
        (
            4.85,
            4.0,
            "Concatenate five digits" if lang == "en" else "Concaténer cinq chiffres",
            "five-character string · keep leading zeros"
            if lang == "en"
            else "chaîne de cinq caractères · garder les zéros initiaux",
            "#F0F9FF",
            PALETTE["teal"],
        ),
        (
            9.25,
            4.0,
            "Rollover consistency" if lang == "en" else "Cohérence des transitions",
            "confidence-gated postprocessing"
            if lang == "en"
            else "post-traitement selon la confiance",
            "#FBE7C2",
            PALETTE["coral"],
        ),
        (
            13.65,
            4.0,
            t["final"],
            "validated five-digit string" if lang == "en" else "chaîne de cinq chiffres validée",
            "#D3EFE3",
            PALETTE["mint"],
        ),
    ]
    fy, fh = 0.65, 0.92
    for x, w, title, subtitle, color, edge in flow:
        draw_box(ax, x, fy, w, fh, title, subtitle, color, edge, 8.8, 7.2)
    flow_centers = [x + w / 2 for x, w, *_ in flow]
    for left_center, right_center in zip(flow_centers[:-1], flow_centers[1:], strict=True):
        ax.annotate(
            "",
            xy=(right_center - 2.0, fy + fh / 2),
            xytext=(left_center + 2.0, fy + fh / 2),
            arrowprops={"arrowstyle": "-|>", "color": PALETTE["teal"], "lw": 1.4},
        )
    output_x = flow_centers[0]
    ax.annotate(
        "",
        xy=(output_x, 1.59),
        xytext=(output_x, join_y),
        arrowprops={"arrowstyle": "-|>", "color": PALETTE["coral"], "lw": 1.3},
    )
    add_caption(fig, t["arch_caption"], fontsize=7.4, width=180)
    out = finish(fig, out_dir, "architecture_cnn", lang, theme)
    if lang == "en":
        mermaid = build_mermaid(shapes, "en")
        path = out_dir / "architecture_cnn.mmd"
        path.write_text(mermaid, encoding="utf-8", newline="\n")
        out.append(path.name)
    else:
        path = out_dir / "architecture_cnn_fr.mmd"
        path.write_text(build_mermaid(shapes, "fr"), encoding="utf-8", newline="\n")
        out.append(path.name)
    return out


def build_mermaid(shapes: dict[str, Any], lang: str) -> str:
    t = TEXT[lang]
    stages = shapes["stages_nchw"]
    prefix = "```mermaid\nflowchart LR\n"
    layer_prefix = "ResNet18 layer" if lang == "en" else "Couche ResNet18"
    pool_label = "Adaptive average pooling" if lang == "en" else "Pooling moyen adaptatif"
    position_word = "vector" if lang == "en" else "vecteur"
    head_label = "Independent linear head" if lang == "en" else "Tête linéaire indépendante"
    stacked_label = "Stacked logits" if lang == "en" else "Logits empilés"
    digit_decisions = "five digit decisions" if lang == "en" else "cinq chiffres prédits"
    softmax_label = "Softmax + argmax per head" if lang == "en" else "Softmax + argmax par tête"
    nodes = [
        f'  crop["{t["crop"]}<br/>RGB · H×W×3"]',
        f'  prep["{t["resize"]}<br/>3×48×160 · /255 · ImageNet mean/std"]',
        f'  stem["{t["stem"]}<br/>{stages["conv1"][1:]} → {stages["maxpool"][1:]} (C×H×W)"]',
        *[
            f'  l{index}["{layer_prefix} {index}<br/>'
            f'{stages[f"layer{index}"][1:]} (C×H×W)"]'
            for index in range(1, 5)
        ],
        f'  pool["{pool_label}<br/>'
        f'{shapes["adaptive_pool_nchw"][1:]} (C×1×5)"]',
        f'  split["{t["split"]}<br/>[B,5,{shapes["position_features_npc"][2]}]"]',
    ]
    edges = ["  crop --> prep --> stem --> l1 --> l2 --> l3 --> l4 --> pool --> split"]
    for index in range(1, 6):
        nodes.extend(
            [
                f'  v{index}["Position {index} {position_word}<br/>'
                f'[B,{shapes["position_features_npc"][2]}]"]',
                f'  h{index}["{head_label} {index}<br/>'
                '512 → 10 logits [B,10]"]',
            ]
        )
        edges.extend([f"  split --> v{index}", f"  v{index} --> h{index}"])
    nodes.extend(
        [
            f'  stacked["{stacked_label} [B,5,10]"]',
            f'  digits["{softmax_label}<br/>{digit_decisions} [B,5]"]',
            f'  concat["{t["concat"]}"]',
            f'  formatted["{t["format"]}"]',
            f'  rollover["{t["rollover"]}"]',
            f'  final["{t["final"]}"]',
        ]
    )
    edges.extend([f"  h{i} --> stacked" for i in range(1, 6)])
    edges.append("  stacked --> digits --> concat --> formatted --> rollover --> final")
    return prefix + "\n".join(nodes + edges) + "\n``\n"


def plot_evolution(out_dir: Path, lang: str, theme: str) -> list[str]:
    t = TEXT[lang]
    versions = ["V1", "V2", "V3", "V4"]
    values = np.array([34.40, 47.20, 64.11, 79.88])
    sizes = ["32×160", "32×160", "48×160", "48×160"]
    budgets = [15, 25, 25, 40]
    selected = [13, 21, 23, 37]
    fig, ax = new_figure(theme, (11.8, 6.9))
    bars = ax.bar(
        versions,
        values,
        color=["#A7D9E7", "#75BFD3", "#398EAA", PALETTE["teal"]],
        width=0.62,
        edgecolor=PALETTE["white"],
        linewidth=1.3,
    )
    bars[-1].set_edgecolor(PALETTE["coral"])
    bars[-1].set_linewidth(2.8)
    ax.set_ylim(0, 110)
    ax.set_ylabel(t["exact"] + " (%)")
    ax.set_title(
        f"{t['model']} · {t['evolution_title']}",
        loc="left",
        fontsize=14.5,
        fontweight="bold",
        pad=14,
    )
    ax.text(
        0.0, 1.01, t["evolution_sub"], transform=ax.transAxes, fontsize=9, color=PALETTE["muted"]
    )
    ax.grid(axis="y", color=PALETTE["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    for bar, value, size, budget, epoch in zip(bars, values, sizes, budgets, selected, strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 2.2,
            f"{format_number(value, lang)}%\n{size} · {budget} {t['epochs']}\n"
            f"{t['selected_epoch_label']} {epoch}",
            ha="center",
            va="bottom",
            fontsize=8.3,
            color=PALETTE["navy"],
        )
    gains = np.diff(values)
    for index, gain in enumerate(gains):
        ax.text(
            index + 0.5,
            10,
            f"+{format_number(gain, lang)} pp",
            ha="center",
            va="center",
            fontsize=8.5,
            color=PALETTE["teal"],
            fontweight="bold",
            bbox={
                "boxstyle": "round,pad=0.25",
                "facecolor": STYLES[theme]["panel"],
                "edgecolor": PALETTE["grid"],
            },
        )
    ax.text(
        0.98,
        0.98,
        t["total_gain"],
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=9.2,
        color=PALETTE["teal"],
        fontweight="bold",
        bbox={
            "boxstyle": "round,pad=0.35",
            "facecolor": STYLES[theme]["panel"],
            "edgecolor": PALETTE["grid"],
        },
    )
    ax.text(
        0.98,
        0.89,
        t["frozen"],
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8.5,
        color=PALETTE["coral"],
        fontweight="bold",
    )
    add_caption(fig, t["evolution_caption"], width=170)
    ax.set_facecolor(STYLES[theme]["panel"])
    style_axis(ax, theme)
    return finish(fig, out_dir, "model_evolution", lang, theme)


def plot_aspect(out_dir: Path, lang: str, theme: str) -> list[str]:
    t = TEXT[lang]
    fig, (geometry, score) = plt.subplots(
        1, 2, figsize=(12.5, 6.5), gridspec_kw={"width_ratios": [1.35, 1.0]}
    )
    fig.subplots_adjust(left=0.04, right=0.98, top=0.82, bottom=0.24, wspace=0.2)
    fig.patch.set_facecolor(STYLES[theme]["background"])
    geometry.set_facecolor(STYLES[theme]["panel"])
    score.set_facecolor(STYLES[theme]["panel"])
    fig.suptitle(
        f"{t['model']} · {t['aspect_title']}",
        x=0.025,
        ha="left",
        fontsize=14.5,
        color=PALETTE["navy"],
        fontweight="bold",
    )
    geometry.set_title(t["geometry"], loc="left", fontsize=10.5, color=PALETTE["navy"])
    # Scale the rectangles from actual H×W dimensions, using one pixel scale for all.
    entries = [
        (t["original_crop"], 60, 200, PALETTE["teal"]),
        ("V2", 32, 160, PALETTE["coral"]),
        ("V3 / V4", 48, 160, PALETTE["blue"]),
    ]
    x_centers = [112, 340, 555]
    scale = 0.56
    geometry.set_xlim(0, 680)
    geometry.set_ylim(0, 105)
    geometry.axis("off")
    for (label, height, width, color), center in zip(entries, x_centers, strict=True):
        box_w, box_h = width * scale, height * scale
        left, bottom = center - box_w / 2, 48 - box_h / 2
        geometry.add_patch(
            Rectangle(
                (left, bottom), box_w, box_h, facecolor="#EAF5F8", edgecolor=color, linewidth=2.2
            )
        )
        # Five outlined windows are a geometry schematic only, not a reading or image.
        cell_w = box_w / 5
        for i in range(5):
            geometry.add_patch(
                Rectangle(
                    (left + i * cell_w + cell_w * 0.08, bottom + box_h * 0.1),
                    cell_w * 0.84,
                    box_h * 0.8,
                    fill=False,
                    edgecolor=color,
                    linewidth=0.8,
                    alpha=0.85,
                )
            )
            geometry.plot(
                [left + i * cell_w + cell_w * 0.22, left + i * cell_w + cell_w * 0.78],
                [48, 48],
                color=color,
                linewidth=1.5,
                alpha=0.65,
            )
        ratio = height / width
        geometry.text(
            center,
            bottom - 7,
            f"{label}\n{height} × {width} · H/W={format_number(ratio, lang)}",
            ha="center",
            va="top",
            fontsize=8,
            color=PALETTE["navy"],
        )
    geometry.text(
        0.5,
        0.04,
        t["geometry_convention"],
        transform=geometry.transAxes,
        ha="center",
        fontsize=8.5,
        color=PALETTE["muted"],
    )
    style_axis(score, theme)
    vals = [47.20, 64.11]
    bars = score.bar(
        ["V2 · 32×160", "V3 · 48×160"], vals, color=[PALETTE["coral"], PALETTE["teal"]], width=0.56
    )
    score.set_ylim(0, 85)
    score.set_ylabel(t["exact"] + " (%)")
    score.set_title(t["v2v3"], loc="left", fontsize=12, color=PALETTE["navy"])
    score.grid(axis="y", color=PALETTE["grid"], linewidth=0.7)
    score.set_axisbelow(True)
    for bar, value in zip(bars, vals, strict=True):
        score.text(
            bar.get_x() + bar.get_width() / 2,
            value + 2,
            f"{format_number(value, lang)}%",
            ha="center",
            fontsize=9,
            fontweight="bold",
            color=PALETTE["navy"],
        )
    add_caption(fig, t["aspect_caption"], fontsize=7.4, width=170)
    return finish(fig, out_dir, "aspect_ratio_comparison", lang, theme)


def confusion_matrix(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    matrix = np.zeros((10, 10), dtype=np.int64)
    for row in frame.itertuples(index=False):
        for actual, predicted in zip(row.target, row.prediction, strict=True):
            matrix[int(actual), int(predicted)] += 1
    return matrix, matrix.sum(axis=1)


def draw_confusion(
    out_dir: Path, frame: pd.DataFrame, lang: str, theme: str, normalized: bool, off_diagonal: bool
) -> list[str]:
    t = TEXT[lang]
    counts, support = confusion_matrix(frame)
    data = counts.astype(float)
    if normalized:
        denom = support[:, None]
        data = np.divide(data, denom, out=np.zeros_like(data), where=denom != 0) * 100
    if off_diagonal:
        data = data.copy()
        np.fill_diagonal(data, 0)
        row_sums = data.sum(axis=1, keepdims=True)
        data = np.divide(data, row_sums, out=np.zeros_like(data), where=row_sums != 0) * 100
        title, label, cmap, filename = (
            t["off_title"],
            t["error_pct"],
            "OrRd",
            "confusion_off_diagonal_validation",
        )
    elif normalized:
        title, label, cmap, filename = (
            t["norm_title"],
            t["row_pct"],
            "YlGnBu",
            "confusion_normalized_validation",
        )
    else:
        title, label, cmap, filename = (
            t["count_title"],
            t["count"],
            "YlGnBu",
            "confusion_validation",
        )
    fig, ax = new_figure(theme, (10.4, 8.7))
    values = data.copy()
    image = ax.imshow(
        values,
        cmap=cmap,
        interpolation="nearest",
        vmin=0,
        vmax=(100 if normalized or off_diagonal else max(1, int(values.max()))),
    )
    ax.set_xticks(range(10), labels=[str(i) for i in range(10)])
    ax.set_yticks(range(10), labels=[f"{i} (n={support[i]})" for i in range(10)])
    ax.set_xlabel(t["predicted"])
    ax.set_ylabel(t["actual"])
    number = "S1" if off_diagonal else "5" if normalized else "4"
    ax.set_title(
        f"{t['model']} · Figure {number} · {title} · n={len(frame) * 5:,}",
        loc="left",
        fontsize=11.5,
        fontweight="bold",
        pad=14,
    )
    for actual in range(10):
        for predicted in range(10):
            value = values[actual, predicted]
            if value > 0:
                shown = (
                    f"{format_number(value, lang, 1)}%"
                    if normalized or off_diagonal
                    else f"{int(value)}"
                )
                ax.text(
                    predicted,
                    actual,
                    shown,
                    ha="center",
                    va="center",
                    fontsize=7.1,
                    color=PALETTE["white"]
                    if value > (70 if normalized or off_diagonal else values.max() * 0.55)
                    else PALETTE["navy"],
                )
    if normalized or off_diagonal:
        principal = sorted(
            (
                (int(counts[actual, predicted]), actual, predicted)
                for actual in range(10)
                for predicted in range(10)
                if actual != predicted and counts[actual, predicted] > 0
            ),
            reverse=True,
        )[:5]
        for _count, actual, predicted in principal:
            ax.add_patch(
                Rectangle(
                    (predicted - 0.48, actual - 0.48),
                    0.96,
                    0.96,
                    fill=False,
                    edgecolor=PALETTE["coral"],
                    linewidth=1.25,
                )
            )
    fig.colorbar(image, ax=ax, fraction=0.045, pad=0.035, label=label)
    caption = (
        t["off_caption"]
        if off_diagonal
        else t["normalized_caption"]
        if normalized
        else t["conf_caption"]
    )
    add_caption(fig, caption, fontsize=7.4, width=170)
    style_axis(ax, theme)
    out = finish(fig, out_dir, filename, lang, theme)
    if not normalized and not off_diagonal:
        csv_path = out_dir / "confusion_validation_counts.csv"
        pd.DataFrame(
            counts,
            index=pd.Index(range(10), name="actual_digit"),
            columns=pd.Index(range(10), name="predicted_digit"),
        ).to_csv(csv_path)
        out.append(csv_path.name)
    return out


def plot_positions(out_dir: Path, frame: pd.DataFrame, lang: str, theme: str) -> list[str]:
    t = TEXT[lang]
    positions = [
        sum(row.target[i] != row.prediction[i] for row in frame.itertuples(index=False))
        for i in range(5)
    ]
    fifth_share = positions[4] / sum(positions)
    share_label = f"{fifth_share:.2%}" if lang == "en" else f"{fifth_share:.2%}".replace(".", ",")
    callout = f"{t['d5_callout']} · {positions[4]} / {sum(positions)} = {share_label}"
    correct = [100 * (1 - count / len(frame)) for count in positions]
    fig, ax = new_figure(theme, (10.2, 6.2))
    colors = ["#75BFD3", "#5EADC6", "#438FAE", "#247E97", PALETTE["coral"]]
    bars = ax.bar(["D1", "D2", "D3", "D4", "D5"], correct, color=colors, width=0.62)
    ax.set_ylim(0, 111)
    ax.set_ylabel(t["digit_acc"])
    position_label = (
        "Digit position · D5 is the rightmost digit"
        if lang == "en"
        else "Position du chiffre · D5 est le plus à droite"
    )
    ax.set_xlabel(position_label)
    ax.set_title(
        f"{t['model']} · {t['position_title']}",
        loc="left",
        fontsize=13.5,
        fontweight="bold",
    )
    ax.grid(axis="y", color=PALETTE["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    for bar, value, errors in zip(bars, correct, positions, strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 1.3,
            f"{format_number(value, lang)}%\n{errors} {t['errors']}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=PALETTE["navy"],
        )
    ax.text(
        0.98,
        0.98,
        callout,
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8.6,
        color=PALETTE["coral"],
        fontweight="bold",
        bbox={
            "boxstyle": "round,pad=0.35",
            "facecolor": STYLES[theme]["panel"],
            "edgecolor": PALETTE["coral"],
        },
    )
    caption = t["position_caption"]
    add_caption(fig, caption, width=165)
    style_axis(ax, theme)
    return finish(fig, out_dir, "precision_position_validation", lang, theme)


def reading_error_counts(frame: pd.DataFrame) -> list[int]:
    wrong_counts = [
        sum(a != p for a, p in zip(row.target, row.prediction, strict=True))
        for row in frame.itertuples(index=False)
    ]
    return [wrong_counts.count(index) for index in range(6)]


def plot_errors(out_dir: Path, frame: pd.DataFrame, lang: str, theme: str) -> list[str]:
    t = TEXT[lang]
    distribution = reading_error_counts(frame)
    position_errors = [
        sum(row.target[i] != row.prediction[i] for row in frame.itertuples(index=False))
        for i in range(5)
    ]
    pairs: dict[tuple[str, str], int] = {}
    for row in frame.itertuples(index=False):
        for actual, predicted in zip(row.target, row.prediction, strict=True):
            if actual != predicted:
                pairs[(actual, predicted)] = pairs.get((actual, predicted), 0) + 1
    top = sorted(pairs.items(), key=lambda item: (-item[1], item[0]))[:8]
    fig, axes = plt.subplots(
        1,
        3,
        figsize=(16.2, 6.4),
        gridspec_kw={"width_ratios": [1.0, 0.9, 1.35]},
    )
    fig.subplots_adjust(left=0.06, right=0.99, top=0.80, bottom=0.23, wspace=0.42)
    fig.patch.set_facecolor(STYLES[theme]["background"])
    fig.suptitle(
        f"{t['model']} · {t['error_title']}",
        x=0.025,
        ha="left",
        fontsize=14,
        color=PALETTE["navy"],
        fontweight="bold",
    )
    for ax in axes:
        style_axis(ax, theme)
    axes[0].bar(range(6), distribution, color=[PALETTE["mint"]] + [PALETTE["coral"]] * 5)
    axes[0].set_xticks(range(6))
    axes[0].set_xlabel("Incorrect digit positions (0–5)")
    axes[0].set_ylabel(t["readings"])
    axes[0].set_title(t["error_dist"], loc="left", fontsize=10, color=PALETTE["navy"])
    axes[0].grid(axis="y", color=PALETTE["grid"], linewidth=0.6)
    for x, value in enumerate(distribution):
        axes[0].text(x, value + max(distribution) * 0.015, str(value), ha="center", fontsize=8)
    axes[1].bar(range(1, 6), position_errors, color=["#75BFD3"] * 4 + [PALETTE["coral"]])
    axes[1].set_xticks(range(1, 6), labels=[f"D{i}" for i in range(1, 6)])
    axes[1].set_xlabel("Digit position")
    axes[1].set_ylabel(t["positions"])
    axes[1].set_title("Errors by position", loc="left", fontsize=10, color=PALETTE["navy"])
    axes[1].grid(axis="y", color=PALETTE["grid"], linewidth=0.6)
    axes[2].barh(range(len(top)), [count for _pair, count in top], color=PALETTE["coral"])
    axes[2].set_yticks(range(len(top)), labels=[f"{a} → {p}" for (a, p), _count in top])
    axes[2].invert_yaxis()
    axes[2].set_xlabel(t["positions"])
    axes[2].set_title(t["pair_title"], loc="left", fontsize=10, color=PALETTE["navy"])
    axes[2].grid(axis="x", color=PALETTE["grid"], linewidth=0.6)
    for y, (_pair, count) in enumerate(top):
        axes[2].text(count + 0.4, y, str(count), va="center", fontsize=8)
    add_caption(fig, t["error_caption"], width=170)
    return finish(fig, out_dir, "errors_validation", lang, theme)


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n <= 0:
        return float("nan"), float("nan")
    p = k / n
    denominator = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denominator
    margin = z * np.sqrt((p * (1 - p) / n) + z * z / (4 * n * n)) / denominator
    return max(0, center - margin), min(1, center + margin)


def parse_tag(series: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    values = series.astype(str).str.strip().str.casefold()
    positive = values.isin({"true", "1", "1.0", "yes"})
    negative = values.isin({"false", "0", "0.0", "no"})
    return positive, negative, ~(positive | negative)


def derive_difficulty(frame: pd.DataFrame) -> dict[str, Any]:
    overall_n = len(frame)
    overall_k = int(frame.target.eq(frame.prediction).sum())
    output: dict[str, Any] = {
        "overall": {"n": overall_n, "correct": overall_k, "exact_match": overall_k / overall_n},
        "tags": {},
    }
    for tag in ("blur", "low_contrast", "glare", "dark", "half_digit"):
        pos, neg, unknown = parse_tag(frame[tag])
        groups = {}
        for key, mask in (("positive", pos), ("negative", neg)):
            rows = frame.loc[mask]
            n = len(rows)
            k = int(rows.target.eq(rows.prediction).sum())
            lo, hi = wilson(k, n)
            d5_errors = int((rows.target.str[4] != rows.prediction.str[4]).sum())
            d5_lo, d5_hi = wilson(d5_errors, n)
            groups[key] = {
                "n": n,
                "correct": k,
                "exact_match": k / n if n else None,
                "wilson_95": [lo, hi],
                "d5_errors": d5_errors,
                "d5_error_rate": d5_errors / n if n else None,
                "d5_error_wilson_95": [d5_lo, d5_hi],
            }
        unknown_rows = frame.loc[unknown]
        unknown_d5_errors = int(
            (unknown_rows.target.str[4] != unknown_rows.prediction.str[4]).sum()
        )
        unknown_d5_low, unknown_d5_high = wilson(unknown_d5_errors, len(unknown_rows))
        output["tags"][tag] = {
            "positive": groups["positive"],
            "negative": groups["negative"],
            "unknown": int(unknown.sum()),
            "unknown_d5": {
                "n": len(unknown_rows),
                "d5_errors": unknown_d5_errors,
                "d5_error_rate": (
                    unknown_d5_errors / len(unknown_rows) if len(unknown_rows) else None
                ),
                "d5_error_wilson_95": [unknown_d5_low, unknown_d5_high],
            },
            "difference_positive_minus_negative_pp": (
                (groups["positive"]["exact_match"] - groups["negative"]["exact_match"]) * 100
                if groups["positive"]["exact_match"] is not None
                and groups["negative"]["exact_match"] is not None
                else None
            ),
        }
    return output


def plot_difficulty(
    out_dir: Path, frame: pd.DataFrame, lang: str, theme: str, analysis: dict[str, Any]
) -> list[str]:
    t = TEXT[lang]
    tags = ["blur", "low_contrast", "glare", "dark", "half_digit"]
    fig, ax = plt.subplots(figsize=(12.4, 7.7))
    fig.subplots_adjust(left=0.17, right=0.98, top=0.82, bottom=0.27)
    fig.patch.set_facecolor(STYLES[theme]["background"])
    style_axis(ax, theme)
    fig.suptitle(
        f"{t['model']} · Figure 8 · {t['difficulty_title']}",
        x=0.025,
        ha="left",
        fontsize=15,
        color=PALETTE["navy"],
        fontweight="bold",
    )
    overall = analysis["overall"]["exact_match"] * 100
    ax.axvline(
        overall,
        color=PALETTE["coral"],
        linestyle="--",
        linewidth=1.5,
        label=f"{t['overall']}: {format_number(overall, lang)}%",
    )
    ylabels = []
    for idx, tag in enumerate(tags):
        result = analysis["tags"][tag]
        unknown_count = result["unknown"]
        ylabels.append(f"{tag} ({t['unknown']} {unknown_count})" if unknown_count else tag)
        for offset, key, color, legend in [
            (-0.15, "positive", PALETTE["teal"], t["tag_present"]),
            (0.15, "negative", PALETTE["aqua"], t["tag_absent"]),
        ]:
            item = result[key]
            if item["n"] == 0:
                continue
            value = item["exact_match"] * 100
            lo, hi = [part * 100 for part in item["wilson_95"]]
            ax.errorbar(
                value,
                idx + offset,
                xerr=[[value - lo], [hi - value]],
                fmt="o",
                color=color,
                ecolor=color,
                capsize=3,
                markersize=5,
                label=legend if idx == 0 else None,
            )
            ax.text(
                hi + 1,
                idx + offset,
            f"{format_number(value, lang, 1)}% n={format_count(item['n'], lang)}",
                va="center",
                fontsize=7.3,
                color=PALETTE["navy"],
            )
        pp = result["difference_positive_minus_negative_pp"]
        if pp is not None:
            ax.text(
                101.3,
                idx,
                f"Δ {format_number(pp, lang, 1, signed=True)} pp",
                va="center",
                fontsize=7.8,
                color=PALETTE["navy"],
                fontweight="bold",
            )
    ax.set_yticks(range(len(tags)), labels=ylabels)
    ax.invert_yaxis()
    ax.set_xlim(0, 124)
    ax.set_xlabel(t["exact"] + " (%)")
    ax.grid(axis="x", color=PALETTE["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        frameon=False,
        loc="lower center",
        bbox_to_anchor=(0.56, 0.105),
        ncol=3,
        fontsize=8,
    )
    add_caption(fig, t["difficulty_caption"], fontsize=7.3, width=170)
    return finish(fig, out_dir, "difficulty_analysis_validation", lang, theme)


def plot_half_digit(out_dir: Path, lang: str, theme: str, analysis: dict[str, Any]) -> list[str]:
    t = TEXT[lang]
    data = analysis["tags"]["half_digit"]
    categories = [
        ("positive", t["half_true"], PALETTE["coral"]),
        ("negative", t["half_false"], PALETTE["teal"]),
        ("unknown", t["half_unknown"], PALETTE["aqua"]),
    ]
    fig, (coverage, rate) = plt.subplots(
        1, 2, figsize=(13.2, 6.4), gridspec_kw={"width_ratios": [1.05, 1.35]}
    )
    fig.subplots_adjust(left=0.11, right=0.98, top=0.80, bottom=0.23, wspace=0.32)
    fig.patch.set_facecolor(STYLES[theme]["background"])
    fig.suptitle(
        f"{t['model']} · Figure 9 · {t['coverage_title']}",
        x=0.025,
        ha="left",
        fontsize=15,
        color=PALETTE["navy"],
        fontweight="bold",
    )
    for ax in (coverage, rate):
        style_axis(ax, theme)
    counts = [data["positive"]["n"], data["negative"]["n"], data["unknown"]]
    coverage.barh(range(3), counts, color=[color for _key, _label, color in categories])
    coverage.set_yticks(range(3), labels=[label for _key, label, _color in categories])
    coverage.invert_yaxis()
    coverage.set_xlabel(t["coverage"])
    coverage.set_xlim(0, 1680 * 1.14)
    for y, (count, (_key, _label, _color)) in enumerate(zip(counts, categories, strict=True)):
        coverage.text(
            count + 12,
            y,
            f"{format_count(count, lang)} "
            f"({format_number(count / 1680 * 100, lang, 1)}%)",
            va="center",
            fontsize=8,
            color=PALETTE["navy"],
        )
    rate.set_title(t["d5_error_rate"], loc="left", fontsize=10, color=PALETTE["navy"])
    for y, (key, _label, color) in enumerate(categories):
        if key == "unknown":
            rows = data["unknown_d5"]
            n = rows["n"]
        else:
            item = data[key]
            n = item["n"]
            rows = item
        if not n:
            continue
        value = rows["d5_error_rate"] * 100
        lo, hi = [part * 100 for part in rows["d5_error_wilson_95"]]
        rate.errorbar(
            value,
            y,
            xerr=[[value - lo], [hi - value]],
            fmt="o",
            color=color,
            capsize=3,
            label=_label,
        )
        rate.text(
            hi + 1.3,
            y,
            f"{format_number(value, lang, 1)}% ({rows['d5_errors']}/{n})",
            va="center",
            fontsize=7.8,
            color=PALETTE["navy"],
        )
    rate.set_yticks(range(3), labels=[label for _key, label, _color in categories])
    rate.invert_yaxis()
    rate.set_xlim(0, 70)
    rate.set_xlabel(t["d5_error_rate"])
    rate.grid(axis="x", color=PALETTE["grid"], linewidth=0.7)
    add_caption(fig, t["coverage_caption"], fontsize=7.3, width=170)
    return finish(fig, out_dir, "half_digit_annotation_coverage", lang, theme)


def plot_performance(out_dir: Path, metrics: dict[str, Any], lang: str, theme: str) -> list[str]:
    t = TEXT[lang]
    val = metrics["postprocessed"]
    test = metrics["recorded_official_test"]
    val_em, test_em = val["exact_match"] * 100, test["exact_match"] * 100
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 6.4))
    fig.subplots_adjust(left=0.11, right=0.98, top=0.75, bottom=0.30, wspace=0.38)
    fig.patch.set_facecolor(STYLES[theme]["background"])
    fig.suptitle(
        f"{t['model']} · Figure 10 · {t['summary_title']}",
        x=0.025,
        ha="left",
        fontsize=15,
        color=PALETTE["navy"],
        fontweight="bold",
    )
    protocols = [
        (
            axes[0],
            t["validation"],
            metrics["n_images"],
            val_em,
            val["digit_accuracy"] * 100,
            val["cer"] * 100,
            PALETTE["teal"],
        ),
        (
            axes[1],
            t["official_test"],
            int(test["sample_count"]),
            test_em,
            test["digit_accuracy"] * 100,
            None,
            PALETTE["coral"],
        ),
    ]
    for ax, label, n, em, digit, cer, color in protocols:
        style_axis(ax, theme)
        cer_label = f" · {t['cer_short']} {format_number(cer, lang)}%" if cer is not None else ""
        ax.set_title(
            f"{label} · n={format_count(n, lang)}{cer_label}",
            loc="left",
            fontsize=9.7,
            color=PALETTE["navy"],
            fontweight="bold",
        )
        bars = ax.barh(
            [t["exact"], t["digit_accuracy_short"]],
            [em, digit],
            color=[color, PALETTE["aqua"]],
            height=0.56,
        )
        ax.set_xlim(0, 110)
        ax.set_xlabel(t["accuracy_axis"])
        ax.grid(axis="x", color=PALETTE["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        for bar, value in zip(bars, [em, digit], strict=True):
            ax.text(
                value + 1.2,
                bar.get_y() + bar.get_height() / 2,
                f"{format_number(value, lang)}%",
                va="center",
                fontsize=9,
                color=PALETTE["navy"],
                fontweight="bold",
            )
    fig.text(
        0.5,
        0.82,
        t["difference_exact"],
        ha="center",
        fontsize=10,
        color=PALETTE["coral"],
        fontweight="bold",
        bbox={
            "boxstyle": "round,pad=0.4",
            "facecolor": STYLES[theme]["panel"],
            "edgecolor": PALETTE["coral"],
        },
    )
    add_caption(fig, t["summary_caption"], fontsize=7.0, width=185)
    return finish(fig, out_dir, "performance_summary", lang, theme)


def make_derived_analysis(frame: pd.DataFrame, metrics: dict[str, Any]) -> dict[str, Any]:
    distribution = reading_error_counts(frame)
    position_counts = [
        sum(row.target[i] != row.prediction[i] for row in frame.itertuples(index=False))
        for i in range(5)
    ]
    overall_em = float(frame.target.eq(frame.prediction).mean())
    official_em = float(metrics["recorded_official_test"]["exact_match"])
    difficulty = derive_difficulty(frame)
    matrix, support = confusion_matrix(frame)
    normalized = np.divide(
        matrix,
        support[:, None],
        out=np.zeros_like(matrix, dtype=float),
        where=support[:, None] != 0,
    )
    half = difficulty["tags"]["half_digit"]
    return {
        "source": "predictions_validation.csv and existing metrics.json; no model re-inference",
        "validation_reading_error_distribution_0_to_5": distribution,
        "fully_correct_readings": int(distribution[0]),
        "incorrect_readings": int(len(frame) - distribution[0]),
        "incorrect_digit_positions": int(sum(position_counts)),
        "total_digit_positions": int(len(frame) * 5),
        "incorrect_digits_by_position": position_counts,
        "fifth_digit_error_share": position_counts[4] / sum(position_counts),
        "rollover_postprocessing_changed_rows": int(
            metrics["rollover_postprocessing_changed_rows"]
        ),
        "confusion_matrix_row_support": support.tolist(),
        "row_normalized_confusion_percent": (normalized * 100).tolist(),
        "half_digit": half,
        "overall_validation_exact_match": overall_em,
        "recorded_official_test_exact_match": official_em,
        "official_test_minus_validation_exact_match_percentage_points": (
            (official_em - overall_em) * 100
        ),
        "wilson_interval": {
            "method": "two-sided nominal 95% Wilson score interval, z=1.959963984540054",
            "caveat": (
                "Descriptive binomial intervals; tag groups overlap and are not causal comparisons."
            ),
        },
        "annotation_caveat": (
            "Blank half_digit tags remain unknown and are excluded from negative groups."
        ),
    }


def verify_inputs(
    out_dir: Path, manifest: dict[str, Any], predictions_path: Path, metrics_path: Path
) -> None:
    expected = manifest.get("generated_artifacts", {})
    for path in (predictions_path, metrics_path):
        if path.name not in expected:
            raise ValueError(f"Evaluation manifest has no recorded hash for {path.name}.")
        if sha256(path) != expected[path.name]:
            raise ValueError(f"Existing source artifact hash mismatch: {path.name}.")
    checkpoint = ROOT / manifest["checkpoint"]["path"]
    if sha256(checkpoint) != CHECKPOINT_SHA256:
        raise ValueError("Frozen checkpoint no longer matches the documented SHA-256.")
    split_path = ROOT / manifest["validation_split"]["path"]
    if sha256(split_path) != manifest["validation_split"]["sha256_raw_bytes"]:
        raise ValueError("Validation split hash differs from the reproduced evaluation manifest.")


def generate_publication_figures(out_dir: Path = EXPERIMENT) -> dict[str, Any]:
    out_dir = out_dir.resolve()
    manifest_path = out_dir / "evaluation_manifest.json"
    predictions_path = out_dir / "predictions_validation.csv"
    metrics_path = out_dir / "metrics.json"
    if not all(path.is_file() for path in (manifest_path, predictions_path, metrics_path)):
        raise FileNotFoundError(
            "Validation prediction CSV, metrics, and evaluation manifest are required."
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        manifest.get("official_test_evaluated") is not False
        or manifest.get("training_or_tuning_performed") is not False
    ):
        raise ValueError("Evaluation manifest violates the frozen validation-only provenance.")
    verify_inputs(out_dir, manifest, predictions_path, metrics_path)
    frame = pd.read_csv(predictions_path, dtype=str, keep_default_na=False)
    required = {
        "filename",
        "target",
        "raw_prediction",
        "prediction",
        "split",
        "half_digit",
        "blur",
        "low_contrast",
        "glare",
        "dark",
    }
    if required - set(frame.columns):
        raise ValueError(
            "Validation predictions lack required columns: "
            f"{sorted(required - set(frame.columns))}."
        )
    if len(frame) != 1680 or frame["split"].ne("val").any():
        raise ValueError("Expected exactly 1,680 validation-only prediction rows.")
    if frame["filename"].duplicated().any():
        raise ValueError("Validation prediction filenames must be unique.")
    if (
        not frame[["target", "raw_prediction", "prediction"]]
        .apply(lambda col: col.map(lambda value: len(value) == 5 and value.isdigit()).all())
        .all()
    ):
        raise ValueError("Prediction readings must remain five-character digit strings.")
    if int(frame["half_digit"].astype(str).str.strip().eq("").sum()) != 1580:
        raise ValueError(
            "Expected 1,580 unknown half_digit annotations; refusing to collapse unknowns."
        )
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    if int(frame.target.eq(frame.prediction).sum()) != 1342:
        raise ValueError(
            "Validation full-reading correctness count no longer matches documented evidence."
        )
    config_path = ROOT / manifest["configuration"]["path"]
    checkpoint_path = ROOT / manifest["checkpoint"]["path"]
    if sha256(config_path) != manifest["configuration"]["sha256"]:
        raise ValueError("Configuration hash differs from the reproduced evaluation manifest.")
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    shapes = measure_architecture(config, checkpoint_path)
    derived = make_derived_analysis(frame, metrics)
    metrics["publication_derived_analysis"] = derived
    metrics_path.write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    generated: set[str] = set()
    difficulty_analysis = derive_difficulty(frame)
    for lang in ("en", "fr"):
        for theme in ("clear", "print"):
            generated.update(architecture_figure(out_dir, lang, theme, shapes))
            generated.update(plot_evolution(out_dir, lang, theme))
            generated.update(plot_aspect(out_dir, lang, theme))
            generated.update(draw_confusion(out_dir, frame, lang, theme, False, False))
            generated.update(draw_confusion(out_dir, frame, lang, theme, True, False))
            generated.update(draw_confusion(out_dir, frame, lang, theme, False, True))
            generated.update(plot_positions(out_dir, frame, lang, theme))
            generated.update(plot_errors(out_dir, frame, lang, theme))
            generated.update(plot_difficulty(out_dir, frame, lang, theme, difficulty_analysis))
            generated.update(plot_half_digit(out_dir, lang, theme, difficulty_analysis))
            generated.update(plot_performance(out_dir, metrics, lang, theme))
    # Keep a compact, machine-readable shape record next to the evaluation provenance.
    manifest["architecture_probe"] = shapes
    manifest["reproduction_script"]["sha256"] = sha256(
        ROOT / manifest["reproduction_script"]["path"]
    )
    manifest["figure_refinement"] = {
        "source_script": "experiments/cnn_multihead_v4/publication_figures.py",
        "source_sha256": sha256(Path(__file__).resolve()),
        "generated_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "command": (
            ".venv-clean\\Scripts\\python.exe experiments\\cnn_multihead_v4\\publication_figures.py"
        ),
        "validation_inference_performed": False,
        "official_test_evaluated": False,
        "styles": ["Clear Water", "white print"],
        "languages": ["English", "French"],
        "derived_from": ["predictions_validation.csv", "metrics.json"],
        "output_filenames": sorted(generated),
    }
    manifest["generated_artifacts"] = {
        path.name: sha256(path)
        for path in sorted(out_dir.iterdir())
        if path.is_file() and path.name != "evaluation_manifest.json"
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return {"figures": len(generated), "derived": derived, "architecture_probe": shapes}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=EXPERIMENT)
    args = parser.parse_args()
    result = generate_publication_figures((ROOT / args.out).resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
