"""Shared Clear Water laboratory UI helpers and bilingual copy."""
# ruff: noqa: E501 -- Bilingual labels and compact UI fragments are intentionally complete.

from __future__ import annotations

import hashlib
from html import escape
from pathlib import Path
from typing import Any

import numpy as np
import streamlit as st

from app.ui.lab_data import validation_examples
from app.ui.scan_data import crop_rgb_image, decode_rgb_image

COPY = {
    "en": {
        "vision_lab": "Vision Lab",
        "model_arena": "Model Arena",
        "stress_lab": "Stress Lab",
        "wheel_lab": "Wheel Lab",
        "subtitle": "Investigate the real model, real predictions, and the data behind them.",
        "data_note": "Interactive examples use validation images or your uploaded crop. The official test split is not used here.",
        "source": "Image source",
        "validation": "Validation example",
        "upload": "Upload a cropped display",
        "gallery_empty": "No local validation image files are available. Extract the supplied dataset into data/raw or upload a crop.",
        "choose_image": "Choose a validation image",
        "upload_image": "Upload a cropped five-digit display",
        "upload_help": "This reader expects the display crop; automatic full-meter detection is unavailable.",
        "original": "Selected real image",
        "crop": "Crop display (percent of image)",
        "left": "Left edge",
        "top": "Top edge",
        "width": "Width",
        "height": "Height",
        "ground_truth": "Validation ground truth",
        "annotations": "Matching validation annotations",
        "annotation_missing": "No matching validation annotation row was found for this filename.",
        "unknown": "Unknown",
        "yes": "Yes",
        "no": "No",
        "model": "Trained local model",
        "no_model": "No matching local checkpoint/config pair is available for this lab.",
        "run": "Run actual inference",
        "run_inspection": "Inspect this real prediction",
        "unavailable": "Unavailable artifacts and capabilities",
        "checkpoint": "Checkpoint",
        "measured_time": "Measured local inference",
        "architecture": "Architecture",
        "parameters": "Parameters",
        "checkpoint_size": "Checkpoint size",
        "cpu_note": "This run executes on the current local process; time includes only the measured model call.",
        "upload_error": "The selected file could not be decoded as a supported image.",
        "inspection_error": "The requested model inspection did not complete.",
        "save_result": "Export actual results as CSV",
        "validation_only": "Validation-only data source",
    },
    "fr": {
        "vision_lab": "Labo Vision",
        "model_arena": "Arène des modèles",
        "stress_lab": "Labo Stress",
        "wheel_lab": "Labo Roues",
        "subtitle": "Explorez le vrai modèle, ses prédictions et les données qui les produisent.",
        "data_note": "Les exemples interactifs utilisent des images de validation ou votre recadrage. Le test officiel n'est pas utilisé ici.",
        "source": "Source de l'image",
        "validation": "Exemple de validation",
        "upload": "Importer un afficheur recadré",
        "gallery_empty": "Aucun fichier de validation local n'est disponible. Extrayez le jeu dans data/raw ou importez un recadrage.",
        "choose_image": "Choisir une image de validation",
        "upload_image": "Importer un afficheur recadré à cinq chiffres",
        "upload_help": "Le lecteur attend un recadrage de l'afficheur ; la détection automatique du compteur entier n'est pas disponible.",
        "original": "Image réelle sélectionnée",
        "crop": "Recadrer l'afficheur (% de l'image)",
        "left": "Bord gauche",
        "top": "Bord haut",
        "width": "Largeur",
        "height": "Hauteur",
        "ground_truth": "Vérité terrain validation",
        "annotations": "Annotations de validation correspondantes",
        "annotation_missing": "Aucune ligne d'annotation de validation ne correspond à ce nom de fichier.",
        "unknown": "Inconnu",
        "yes": "Oui",
        "no": "Non",
        "model": "Modèle local entraîné",
        "no_model": "Aucun couple local checkpoint/config correspondant n'est disponible pour ce labo.",
        "run": "Lancer une inférence réelle",
        "run_inspection": "Inspecter cette prédiction réelle",
        "unavailable": "Artefacts et fonctions indisponibles",
        "checkpoint": "Checkpoint",
        "measured_time": "Inférence locale mesurée",
        "architecture": "Architecture",
        "parameters": "Paramètres",
        "checkpoint_size": "Taille du checkpoint",
        "cpu_note": "Ce calcul s'exécute localement ; le temps indiqué couvre uniquement l'appel du modèle.",
        "upload_error": "Le fichier sélectionné ne peut pas être décodé en tant qu'image prise en charge.",
        "inspection_error": "L'inspection du modèle demandée n'a pas abouti.",
        "save_result": "Exporter les résultats réels en CSV",
        "validation_only": "Source limitée à la validation",
    },
}


def t(lang: str, key: str) -> str:
    return COPY.get(lang, COPY["en"]).get(key, COPY["en"].get(key, key))


def image_fingerprint(image: np.ndarray) -> str:
    """Return a content hash so a cached result cannot attach to a same-named new image."""
    array = np.ascontiguousarray(image)
    return hashlib.sha256(array.shape.__repr__().encode("ascii") + array.tobytes()).hexdigest()


def render_lab_header(lang: str, page_key: str, title: str, subtitle: str, color: str) -> None:
    st.html(
        f'<main id="hz-main" class="hz-lab-page" data-lab="{escape(page_key)}" '
        f'style="--hz-lab-accent:{color}" lang="{escape(lang)}">'
        f'<span class="hz-lab-eyebrow">HYDROZERO · {escape(t(lang, page_key).upper())}</span>'
        f'<h1>{escape(title)}</h1><p class="hz-lab-subtitle">{escape(subtitle)}</p>'
        f'<p class="hz-lab-data-note">{escape(t(lang, "data_note"))}</p>'
        "</main>"
    )


def render_lab_footer() -> None:
    st.html('<div class="hz-lab-footer" aria-hidden="true"></div>')


def image_source(lang: str, page_key: str) -> tuple[np.ndarray | None, dict[str, Any] | None]:
    """Select one real validation example or decode an uploaded image, then crop it."""
    options = [t(lang, "validation"), t(lang, "upload")]
    mode = st.radio(t(lang, "source"), options, horizontal=True, key=f"{page_key}-source")
    selected: dict[str, Any] | None = None
    original: np.ndarray | None = None
    if mode == options[0]:
        try:
            examples = validation_examples(limit=240)
        except (OSError, ValueError) as error:
            st.error(f"Validation data integrity check failed: {error}")
            return None, None
        if not examples:
            st.info(t(lang, "gallery_empty"))
            return None, None
        names = [item["name"] for item in examples]
        selected_name = st.selectbox(
            t(lang, "choose_image"),
            names,
            format_func=lambda name: f"{name} · validation",
            key=f"{page_key}-validation-example",
        )
        selected = next(item for item in examples if item["name"] == selected_name)
        try:
            original = decode_rgb_image(Path(selected["path"]).read_bytes())
        except (OSError, ValueError):
            st.error(t(lang, "upload_error"))
            return None, selected
    else:
        uploaded = st.file_uploader(
            t(lang, "upload_image"),
            type=["jpg", "jpeg", "png", "bmp"],
            max_upload_size=20,
            key=f"{page_key}-upload",
            help=t(lang, "upload_help"),
        )
        if uploaded is None:
            return None, None
        try:
            original = decode_rgb_image(uploaded.getvalue())
        except ValueError:
            st.error(t(lang, "upload_error"))
            return None, None
        selected = {
            "name": Path(uploaded.name).name,
            "label": None,
            "tags": None,
            "split": "upload",
        }

    if original is None:
        return None, selected
    with st.expander(t(lang, "crop"), expanded=False):
        left_col, right_col = st.columns(2)
        with left_col:
            left = st.slider(t(lang, "left"), 0, 90, 0, 1, key=f"{page_key}-crop-left")
            width = st.slider(t(lang, "width"), 1, 100, 100, 1, key=f"{page_key}-crop-width")
        with right_col:
            top = st.slider(t(lang, "top"), 0, 90, 0, 1, key=f"{page_key}-crop-top")
            height = st.slider(t(lang, "height"), 1, 100, 100, 1, key=f"{page_key}-crop-height")
    cropped = crop_rgb_image(original, left, top, width, height)
    original_col, crop_col = st.columns(2)
    original_col.image(
        original, caption=f"{t(lang, 'original')} · {selected['name']}", width="stretch"
    )
    crop_col.image(cropped, caption=t(lang, "upload_help"), width="stretch")
    return cropped, selected


def show_source_metadata(lang: str, selected: dict[str, Any] | None) -> None:
    if not selected:
        return
    if selected.get("split") == "val":
        st.caption(f"{t(lang, 'ground_truth')}: `{selected['label']}` · {selected['name']}")
    tags = selected.get("tags")
    if selected.get("split") == "val" and tags is None:
        st.caption(t(lang, "annotation_missing"))
    elif selected.get("split") == "val" and tags:
        rows = []
        for key, value in tags.items():
            shown = t(lang, "unknown") if value is None else t(lang, "yes" if value else "no")
            rows.append(f"{key.replace('_', ' ')}: **{shown}**")
        st.caption(f"{t(lang, 'annotations')} · " + " · ".join(rows))
