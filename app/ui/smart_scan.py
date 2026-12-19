"""Clear Water Smart Scan, human verification, and session history pages."""
# ruff: noqa: E501 -- compact bilingual labels and HTML fragments belong to the UI.

from __future__ import annotations

import csv
import io
import json
import os
import time
import urllib.error
import urllib.request
from html import escape
from pathlib import Path
from typing import Any

import streamlit as st
import yaml

from app.prediction_clients import HTTPPredictionClient, LocalPredictionClient
from app.ui.scan_data import (
    compact_image_data_uri,
    crop_rgb_image,
    decode_rgb_image,
    estimate_image_quality,
    make_passport,
    passport_report_html,
    validate_five_digit_reading,
    validation_difficulty_tags,
    validation_examples,
)
from app.ui.session_store import add_reading, get_reading, list_readings
from app.ui.theme import apply_smart_scan_styles

LOCAL_CANDIDATES = {
    "cnn_multihead_strong_aspect_40ep": "CNN multi-head · ResNet18 · 48×160",
    "cnn_multihead_strong": "CNN multi-head · ResNet18 · strong",
    "cnn_multihead": "CNN multi-head · ResNet18 · baseline",
    "vit_multihead": "ViT multi-head",
    "vit_queries": "ViT queries",
    "trocr_small": "TrOCR small",
    "crnn_ctc": "CRNN + CTC",
}
DIFFICULTY_LABELS = {
    "blur": "Blur",
    "low_contrast": "Low contrast",
    "glare": "Glare",
    "dark": "Dark",
    "half_digit": "Half digit",
}
COPY = {
    "en": {
        "eyebrow": "HYDROZERO · SMART SCAN",
        "title": "From a drop to data.",
        "subtitle": "Capture. Analyze. Understand. Verify.",
        "capture": "01 / CAPTURE",
        "capture_title": "Scan your meter",
        "source": "Image source",
        "upload": "Upload",
        "camera": "Camera",
        "demo": "Validation gallery",
        "upload_help": "Upload a clear photo. HydroZero does not automatically find the display.",
        "camera_help": "Camera access depends on your browser and device permissions.",
        "examples_missing": "No local validation examples are available in this checkout.",
        "example_hint": "Examples come from the validation split only. Labels are not shown before inference.",
        "crop": "Adjust crop",
        "crop_help": "Move the crop edges until all five wheels are visible, with little extra space.",
        "left": "Left edge (%)",
        "top": "Top edge (%)",
        "width": "Crop width (%)",
        "height": "Crop height (%)",
        "original": "Original image",
        "submitted_crop": "Crop sent to the reader",
        "quality": "Image quality · frontend estimates",
        "quality_note": "Heuristic estimates only; these are not official dataset difficulty labels.",
        "brightness": "Mean brightness",
        "contrast": "Contrast spread",
        "sharpness": "Sharpness estimate",
        "dataset_tags": "Matching validation annotations",
        "unknown": "Unknown",
        "model": "Recognition model",
        "unavailable": "Unavailable models",
        "no_models": "No trained local checkpoint or reachable API model is available.",
        "api_unreachable": "The configured inference API could not provide its model list.",
        "analyze": "Analyze crop",
        "analyzing": "Analyzing the selected crop…",
        "reset": "Replace image / reset crop",
        "instructions": "Crop around the complete five-digit display. Full-meter detection is not part of this reader.",
        "intelligence": "02 / INTELLIGENCE",
        "passport": "Digital Reading Passport",
        "empty": "No reading yet",
        "empty_help": "Choose an image, adjust the crop, and run the selected available reader.",
        "prediction": "AI proposal",
        "final": "Human-confirmed reading",
        "status_pending": "Needs human verification",
        "status_verified": "Verified",
        "status_corrected": "Corrected by a human",
        "duration": "Measured client inference time",
        "score": "Raw model score",
        "score_note": "Uncalibrated model softmax score; not a probability of correctness.",
        "review": "One or more digit scores are below the experimental 0.60 review threshold. Please inspect the wheels.",
        "verify": "Verify this reading ✓",
        "correct": "Inspect / correct digits",
        "save_correction": "Save human correction",
        "correction_saved": "Human correction saved. The original AI proposal is preserved.",
        "edit_digit": "Digit",
        "passport_id": "Passport ID",
        "timestamp": "Captured at",
        "human_status": "Human status",
        "final_none": "Not confirmed",
        "image_pair": "Passport image record",
        "report": "Download printable passport (HTML)",
        "report_note": "Open the downloaded report and choose Print → Save as PDF in your browser.",
        "history_title": "Reading History",
        "history_caption": "Held temporarily in this app session's server memory; cleared on restart or when an old session is evicted.",
        "history_empty": "No scans are recorded in this session yet.",
        "history_no_match": "No matching readings were found.",
        "history_results": "Matching passports",
        "captured": "Captured",
        "confirmed": "Confirmed",
        "verification_status": "Status",
        "search": "Search readings, models or image names",
        "filter_status": "Verification status",
        "all": "All statuses",
        "export_csv": "Download session history CSV",
        "select_record": "Inspect a passport",
        "source_upload": "Upload",
        "source_camera": "Camera",
        "source_validation": "Validation example",
        "not_processed": "The reader resizes its input internally. The project API does not return a separate preprocessed image, so no synthetic processed preview is shown.",
        "failure": "Inference did not finish. Check model/API availability and try another crop.",
        "elapsed_caption": "Elapsed time around the actual prediction call (includes API/network time when remote).",
    },
    "fr": {
        "eyebrow": "HYDROZERO · LECTURE IA",
        "title": "De la goutte aux données.",
        "subtitle": "Capturer. Analyser. Comprendre. Vérifier.",
        "capture": "01 / CAPTURE",
        "capture_title": "Photographiez le compteur",
        "source": "Source de l’image",
        "upload": "Importer",
        "camera": "Caméra",
        "demo": "Galerie validation",
        "upload_help": "Importez une photo nette. HydroZero ne détecte pas automatiquement l’afficheur.",
        "camera_help": "L’accès caméra dépend du navigateur et des autorisations de l’appareil.",
        "examples_missing": "Aucun exemple local de validation n’est disponible dans ce dossier.",
        "example_hint": "Les exemples viennent uniquement du split de validation. Les labels restent cachés avant l’inférence.",
        "crop": "Ajuster le recadrage",
        "crop_help": "Déplacez les bords pour afficher les cinq roues, avec peu d’espace supplémentaire.",
        "left": "Bord gauche (%)",
        "top": "Bord supérieur (%)",
        "width": "Largeur du recadrage (%)",
        "height": "Hauteur du recadrage (%)",
        "original": "Image originale",
        "submitted_crop": "Recadrage envoyé au lecteur",
        "quality": "Qualité · estimations frontend",
        "quality_note": "Estimations heuristiques uniquement, pas des annotations officielles du jeu.",
        "brightness": "Luminosité moyenne",
        "contrast": "Étendue du contraste",
        "sharpness": "Estimation de netteté",
        "dataset_tags": "Annotations correspondantes de validation",
        "unknown": "Inconnu",
        "model": "Modèle de reconnaissance",
        "unavailable": "Modèles indisponibles",
        "no_models": "Aucun checkpoint local entraîné ni modèle API accessible.",
        "api_unreachable": "L’API configurée n’a pas fourni sa liste de modèles.",
        "analyze": "Analyser le recadrage",
        "analyzing": "Analyse du recadrage…",
        "reset": "Remplacer l’image / réinitialiser",
        "instructions": "Recadrez l’afficheur entier à cinq chiffres. La détection du compteur complet n’est pas intégrée.",
        "intelligence": "02 / INTELLIGENCE",
        "passport": "Passeport numérique de lecture",
        "empty": "Aucune lecture pour l’instant",
        "empty_help": "Choisissez une image, ajustez le recadrage et lancez un lecteur disponible.",
        "prediction": "Proposition IA",
        "final": "Lecture confirmée par l’humain",
        "status_pending": "À vérifier par une personne",
        "status_verified": "Vérifiée",
        "status_corrected": "Corrigée par une personne",
        "duration": "Temps mesuré de l’inférence client",
        "score": "Score brut du modèle",
        "score_note": "Score softmax non calibré ; ce n’est pas une probabilité d’exactitude.",
        "review": "Au moins un score est inférieur au seuil expérimental de revue 0,60. Vérifiez les roues.",
        "verify": "Confirmer cette lecture ✓",
        "correct": "Inspecter / corriger les chiffres",
        "save_correction": "Enregistrer la correction humaine",
        "correction_saved": "Correction enregistrée. La proposition IA d’origine est conservée.",
        "edit_digit": "Chiffre",
        "passport_id": "ID du passeport",
        "timestamp": "Capture effectuée le",
        "human_status": "Statut humain",
        "final_none": "Non confirmée",
        "image_pair": "Images du passeport",
        "report": "Télécharger le passeport imprimable (HTML)",
        "report_note": "Ouvrez le rapport puis choisissez Imprimer → Enregistrer en PDF dans le navigateur.",
        "history_title": "Historique des lectures",
        "history_caption": "Conservé temporairement en mémoire pour cette session ; effacé au redémarrage ou si une ancienne session est évincée.",
        "history_empty": "Aucun scan enregistré dans cette session.",
        "history_no_match": "Aucune lecture correspondante n’a été trouvée.",
        "history_results": "Passeports correspondants",
        "captured": "Capture",
        "confirmed": "Confirmée",
        "verification_status": "Statut",
        "search": "Rechercher lectures, modèles ou noms d’images",
        "filter_status": "Statut de vérification",
        "all": "Tous les statuts",
        "export_csv": "Télécharger l’historique de session (CSV)",
        "select_record": "Inspecter un passeport",
        "source_upload": "Import",
        "source_camera": "Caméra",
        "source_validation": "Exemple validation",
        "not_processed": "Le lecteur redimensionne son entrée en interne. L’API ne renvoie pas d’image prétraitée distincte ; aucun aperçu transformé artificiel n’est affiché.",
        "failure": "L’inférence a échoué. Vérifiez le modèle ou l’API, puis réessayez avec un autre recadrage.",
        "elapsed_caption": "Durée mesurée autour de l’appel de prédiction (réseau inclus si API distante).",
    },
}


def _t(lang: str, key: str) -> str:
    return COPY.get(lang, COPY["en"]).get(key, COPY["en"].get(key, key))


def _api_models(base_url: str) -> tuple[list[tuple[str, str]], bool]:
    """Read the existing /models endpoint without changing its contract."""
    try:
        request = urllib.request.Request(f"{base_url.rstrip('/')}/models", method="GET")
        with urllib.request.urlopen(request, timeout=2.5) as response:
            payload = response.read()
        body = json.loads(payload.decode("utf-8"))
        rows = body.get("models") if isinstance(body, dict) else None
        if not isinstance(rows, list):
            return [], False
        return [
            (row["id"], row.get("name", row["id"]))
            for row in rows
            if isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"]
        ], True
    except (OSError, TimeoutError, urllib.error.URLError, ValueError, UnicodeError):
        return [], False


def _local_models() -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    available: list[tuple[str, str]] = []
    unavailable: list[tuple[str, str]] = []
    for model_id, label in LOCAL_CANDIDATES.items():
        config_path = Path("configs") / f"{model_id}.yaml"
        weights_path = Path("models") / f"{model_id}.pt"
        if config_path.is_file() and weights_path.is_file():
            available.append((model_id, label))
        else:
            missing = "checkpoint" if not weights_path.is_file() else "configuration"
            unavailable.append(
                (label, f"{missing}: {weights_path if missing == 'checkpoint' else config_path}")
            )
    return available, unavailable


@st.cache_resource(show_spinner=False)
def _load_local_reader(model_id: str) -> Any:
    """Load an existing trained checkpoint; never construct an untrained inference model."""
    config_path = Path("configs") / f"{model_id}.yaml"
    weights_path = Path("models") / f"{model_id}.pt"
    if not config_path.is_file() or not weights_path.is_file():
        raise FileNotFoundError(
            f"A trained checkpoint and matching config are required for {model_id}."
        )
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or not isinstance(config.get("model"), dict):
        raise ValueError(f"Invalid model configuration: {config_path}")
    from src.models.factory import build_reader

    reader = build_reader(config, checkpoint_loaded=True)
    reader.load(weights_path)
    return reader


def _store_passport(passport: dict[str, Any], session_id: str) -> None:
    add_reading(session_id, passport)
    st.session_state["hz_active_passport_id"] = passport["id"]


def _passport_by_id(passport_id: str | None, session_id: str) -> dict[str, Any] | None:
    return get_reading(session_id, passport_id)


def _status_label(passport: dict[str, Any], lang: str) -> str:
    key = {
        "pending": "status_pending",
        "verified": "status_verified",
        "corrected": "status_corrected",
    }.get(passport["verification"], "status_pending")
    return _t(lang, key)


def _render_wheels(reading: str, scores: list[float], lang: str) -> None:
    wheels = "".join(
        f'<span class="hz-scan-wheel" aria-label="Digit {index + 1}: {digit}">'
        f"<b>{escape(digit)}</b><small>{float(scores[index]):.0%}</small></span>"
        for index, digit in enumerate(reading)
    )
    st.html(
        f'<div class="hz-scan-wheel-window" role="group" aria-label="{escape(_t(lang, "prediction"))}">{wheels}</div>'
    )


def _render_tags(tags: dict[str, bool | None] | None, lang: str) -> None:
    if tags is None:
        return
    st.markdown(f"**{_t(lang, 'dataset_tags')}**")
    rendered = []
    for key, value in tags.items():
        status = (
            _t(lang, "unknown")
            if value is None
            else ("Yes" if value else "No")
            if lang == "en"
            else ("Oui" if value else "Non")
        )
        rendered.append(f"`{DIFFICULTY_LABELS[key]}: {status}`")
    st.markdown(" · ".join(rendered))
    st.caption("Tags are attached only to a filename + validation split + matching label.")


def _render_passport(passport: dict[str, Any], lang: str, *, actions: bool = True) -> None:
    _render_wheels(passport["prediction"], passport["digit_scores"], lang)
    st.caption(
        f"{_t(lang, 'prediction')}: {passport['prediction']} · {_status_label(passport, lang)}"
    )
    cols = st.columns(3)
    cols[0].metric(_t(lang, "passport_id"), passport["id"])
    cols[1].metric(_t(lang, "duration"), f"{passport['elapsed_ms']:.1f} ms")
    cols[2].metric(_t(lang, "model"), passport["model_label"])
    st.caption(_t(lang, "elapsed_caption"))
    st.caption(_t(lang, "score_note"))
    st.markdown(
        " · ".join(
            f"**D{index + 1}:** {float(score):.1%}"
            for index, score in enumerate(passport["digit_scores"])
        )
    )
    if min(passport["digit_scores"]) < 0.60:
        st.warning(_t(lang, "review"))
    _render_tags(passport.get("difficulty_tags"), lang)

    final_value = passport.get("final_reading")
    st.markdown(f"**{_t(lang, 'final')}:** `{final_value or _t(lang, 'final_none')}`")
    if actions:
        if passport["verification"] == "pending":
            if st.button(_t(lang, "verify"), type="primary", key=f"hz-verify-{passport['id']}"):
                passport["final_reading"] = passport["prediction"]
                passport["verification"] = "verified"
                st.rerun()
        with st.expander(_t(lang, "correct"), expanded=passport["verification"] == "corrected"):
            keys = [f"hz-correct-{passport['id']}-{index}" for index in range(5)]
            with st.form(f"hz-correction-form-{passport['id']}"):
                columns = st.columns(5, gap="small")
                seed = passport.get("final_reading") or passport["prediction"]
                for index, column in enumerate(columns):
                    with column:
                        st.selectbox(
                            f"{_t(lang, 'edit_digit')} {index + 1}",
                            list("0123456789"),
                            index=int(seed[index]),
                            key=keys[index],
                        )
                save = st.form_submit_button(_t(lang, "save_correction"))
            if save:
                corrected = validate_five_digit_reading(
                    "".join(st.session_state[key] for key in keys)
                )
                passport["final_reading"] = corrected
                passport["verification"] = (
                    "verified" if corrected == passport["prediction"] else "corrected"
                )
                st.success(_t(lang, "correction_saved"))
                st.rerun()
    with st.expander(_t(lang, "image_pair")):
        image_cols = st.columns(2)
        with image_cols[0]:
            st.image(passport["original_data_uri"], caption=_t(lang, "original"), width="stretch")
        with image_cols[1]:
            st.image(passport["crop_data_uri"], caption=_t(lang, "submitted_crop"), width="stretch")
    report = passport_report_html(passport)
    st.download_button(
        _t(lang, "report"),
        report,
        file_name=f"{passport['id']}.html",
        mime="text/html",
        on_click="ignore",
        key=f"hz-report-{passport['id']}",
    )
    st.caption(_t(lang, "report_note"))


def render_smart_scan(lang: str, session_id: str) -> None:
    """Render real image acquisition, crop review, model inference and passport UI."""
    lang = lang if lang in COPY else "en"
    apply_smart_scan_styles()
    st.html(
        f'<main class="hz-scan-page" id="hz-main" lang="{lang}">'
        f'<span class="hz-scan-eyebrow">{escape(_t(lang, "eyebrow"))}</span>'
        f"<h1>{escape(_t(lang, 'title'))}</h1><p>{escape(_t(lang, 'subtitle'))}</p></main>"
    )
    api_url = os.environ.get("HYDROZERO_API_URL", "").strip()
    unavailable: list[tuple[str, str]] = []
    api_reachable = True
    if api_url:
        model_options, api_reachable = _api_models(api_url)
    else:
        model_options, unavailable = _local_models()
    examples = validation_examples()
    active_id = st.session_state.get("hz_active_passport_id")
    if "hz_active_passport_id" not in st.session_state:
        existing_records = list_readings(session_id)
        active_id = existing_records[0]["id"] if existing_records else None
    passport = _passport_by_id(active_id, session_id)

    left_col, right_col = st.columns([1, 1], gap="large")
    with left_col:
        with st.container(border=True, key="hz-scan-capture"):
            st.html('<span class="hz-scan-card-marker hz-scan-capture-marker"></span>')
            st.markdown(f"### {_t(lang, 'capture')} · {_t(lang, 'capture_title')}")
            version = st.session_state.get("hz_scan_input_version", 0)
            source_key = f"hz-source-{version}"
            source = st.radio(
                _t(lang, "source"),
                [_t(lang, "upload"), _t(lang, "camera"), _t(lang, "demo")],
                horizontal=True,
                key=source_key,
                label_visibility="collapsed",
            )
            image_bytes: bytes | None = None
            source_name = ""
            source_kind = "upload"
            example: dict[str, str] | None = None
            image_error = ""
            if source == _t(lang, "upload"):
                uploaded = st.file_uploader(
                    _t(lang, "upload_help"),
                    type=["jpg", "jpeg", "png", "bmp"],
                    max_upload_size=20,
                    key=f"hz-upload-{version}",
                )
                if uploaded is not None:
                    image_bytes = uploaded.getvalue()
                    source_name = Path(uploaded.name).name
                    source_kind = "upload"
            elif source == _t(lang, "camera"):
                st.caption(_t(lang, "camera_help"))
                camera_image = st.camera_input("Capture meter image", key=f"hz-camera-{version}")
                if camera_image is not None:
                    image_bytes = camera_image.getvalue()
                    source_name = "camera-capture.jpg"
                    source_kind = "camera"
            elif source == _t(lang, "demo"):
                if not examples:
                    st.info(_t(lang, "examples_missing"))
                else:
                    by_name = {item["name"]: item for item in examples}
                    selected_name = st.selectbox(
                        _t(lang, "demo"),
                        list(by_name),
                        format_func=lambda name: f"{name} · validation",
                        key=f"hz-demo-{version}",
                    )
                    example = by_name[selected_name]
                    try:
                        image_bytes = Path(example["path"]).read_bytes()
                        source_name = example["name"]
                        source_kind = "validation_demo"
                    except OSError:
                        image_error = (
                            "The selected validation image is unavailable in this checkout."
                        )
                    st.caption(_t(lang, "example_hint"))

            original = None
            image_token = "empty"
            if image_bytes is not None:
                import hashlib

                image_token = hashlib.sha256(image_bytes).hexdigest()[:12]
                try:
                    original = decode_rgb_image(image_bytes)
                except ValueError as error:
                    image_error = str(error)
            if image_error:
                st.error(image_error)

            crop = None
            tags = None
            if original is not None:
                st.image(
                    original, caption=f"{_t(lang, 'original')} · {source_name}", width="stretch"
                )
                st.caption(_t(lang, "instructions"))
                with st.expander(_t(lang, "crop"), expanded=True):
                    st.caption(_t(lang, "crop_help"))
                    grid_a, grid_b = st.columns(2)
                    with grid_a:
                        left = st.slider(
                            _t(lang, "left"), 0, 90, 0, 1, key=f"hz-left-{image_token}"
                        )
                        crop_width = st.slider(
                            _t(lang, "width"), 1, 100, 100, 1, key=f"hz-width-{image_token}"
                        )
                    with grid_b:
                        top = st.slider(_t(lang, "top"), 0, 90, 0, 1, key=f"hz-top-{image_token}")
                        crop_height = st.slider(
                            _t(lang, "height"), 1, 100, 100, 1, key=f"hz-height-{image_token}"
                        )
                crop = crop_rgb_image(original, left, top, crop_width, crop_height)
                st.image(crop, caption=_t(lang, "submitted_crop"), width="stretch")
                quality = estimate_image_quality(crop)
                st.markdown(f"**{_t(lang, 'quality')}**")
                qcols = st.columns(3)
                qcols[0].metric(_t(lang, "brightness"), f"{quality['brightness_mean']:.0f}/255")
                qcols[1].metric(_t(lang, "contrast"), f"{quality['contrast_std']:.0f}")
                qcols[2].metric(
                    _t(lang, "sharpness"), f"{quality['sharpness_laplacian_variance']:.0f}"
                )
                st.caption(_t(lang, "quality_note"))
                if example is not None:
                    try:
                        tags = validation_difficulty_tags(example["name"], example["label"])
                    except (OSError, ValueError) as error:
                        st.warning(f"Validation annotation omitted: {error}")
                    _render_tags(tags, lang)

            if model_options:
                labels = {model_id: label for model_id, label in model_options}
                selected_model = st.selectbox(
                    _t(lang, "model"),
                    [item[0] for item in model_options],
                    format_func=lambda model_id: labels[model_id],
                    key="hz-scan-model",
                )
            else:
                selected_model = None
                if api_url and not api_reachable:
                    st.warning(_t(lang, "api_unreachable"))
                st.info(_t(lang, "no_models"))
            if unavailable:
                with st.expander(_t(lang, "unavailable")):
                    for label, detail in unavailable:
                        st.caption(f"{label} — {detail}")
            run = st.button(
                _t(lang, "analyze"),
                type="primary",
                use_container_width=True,
                disabled=original is None or crop is None or selected_model is None,
                key=f"hz-analyze-{version}-{image_token}",
            )
            if run:
                started = time.perf_counter()
                try:
                    st.markdown(
                        '<div class="hz-scan-progress" role="status" aria-live="polite">'
                        f'<span class="hz-scan-progress-line"></span>{escape(_t(lang, "analyzing"))}</div>',
                        unsafe_allow_html=True,
                    )
                    with st.spinner(_t(lang, "analyzing")):
                        if api_url:
                            reader_client = HTTPPredictionClient(api_url, selected_model)
                        else:
                            reader_client = LocalPredictionClient(
                                _load_local_reader(selected_model)
                            )
                        reading = reader_client.predict(crop)
                    elapsed_ms = (time.perf_counter() - started) * 1000
                    passport = make_passport(
                        reading=reading.text,
                        scores=reading.digit_confidences,
                        model_id=selected_model,
                        model_label=labels[selected_model],
                        elapsed_ms=elapsed_ms,
                        source_name=source_name,
                        source_kind=source_kind,
                        original_data_uri=compact_image_data_uri(original),
                        crop_data_uri=compact_image_data_uri(crop),
                        tags=tags,
                    )
                    _store_passport(passport, session_id)
                    st.rerun()
                except (
                    Exception
                ) as error:  # UI shows recovery copy; technical detail stays inspectable.
                    st.error(_t(lang, "failure"))
                    with st.expander("Technical details"):
                        st.code(f"{type(error).__name__}: {error}")
            if st.button(_t(lang, "reset"), key=f"hz-reset-{version}"):
                st.session_state["hz_scan_input_version"] = version + 1
                st.session_state.pop("hz_active_passport_id", None)
                st.rerun()

    with right_col:
        with st.container(border=True, key="hz-scan-intelligence"):
            st.html('<span class="hz-scan-card-marker hz-scan-intelligence-marker"></span>')
            st.markdown(f"### {_t(lang, 'intelligence')} · {_t(lang, 'passport')}")
            passport = _passport_by_id(
                st.session_state.get("hz_active_passport_id", active_id), session_id
            )
            if passport is None:
                st.info(f"**{_t(lang, 'empty')}**\n\n{_t(lang, 'empty_help')}")
            else:
                _render_passport(passport, lang)
    st.html(
        f'<p class="hz-scan-preprocess-note" lang="{lang}">{escape(_t(lang, "not_processed"))}</p>'
    )


def render_reading_history(lang: str, session_id: str) -> None:
    """Render searchable session history, record details, and CSV/HTML exports."""
    lang = lang if lang in COPY else "en"
    apply_smart_scan_styles()
    records = list_readings(session_id)
    st.html(
        f'<main class="hz-scan-page hz-history-page" id="hz-main" lang="{lang}">'
        f'<span class="hz-scan-eyebrow">HYDROZERO · RESEARCH RECORDS</span>'
        f"<h1>{escape(_t(lang, 'history_title'))}</h1>"
        f"<p>{escape(_t(lang, 'history_caption'))}</p></main>"
    )
    if not records:
        with st.container(border=True, key="hz-history-empty"):
            st.info(_t(lang, "history_empty"))
        return
    search_col, status_col = st.columns([2, 1])
    with search_col:
        query = st.text_input(_t(lang, "search"), key="hz-history-search").strip().casefold()
    with status_col:
        selected_status = st.selectbox(
            _t(lang, "filter_status"),
            [_t(lang, "all"), "pending", "verified", "corrected"],
            format_func=lambda value: (
                _t(lang, "all")
                if value == _t(lang, "all")
                else _status_label({"verification": value}, lang)
            ),
            key="hz-history-status",
        )
    filtered = [
        row
        for row in records
        if (selected_status == _t(lang, "all") or row["verification"] == selected_status)
        and (
            not query
            or query
            in " ".join(
                str(row.get(key, ""))
                for key in ("prediction", "final_reading", "model_label", "source_name", "id")
            ).casefold()
        )
    ]
    rows = [
        {
            "Passport ID": row["id"],
            "Captured": row["created_at"],
            "Prediction": row["prediction"],
            "Confirmed": row.get("final_reading") or "—",
            "Model": row["model_label"],
            "Status": row["verification"],
            "Time (ms)": row["elapsed_ms"],
        }
        for row in filtered
    ]
    status_labels = {item["id"]: _status_label(item, lang) for item in filtered}
    history_cards = "".join(
        '<article class="hz-history-item" role="listitem">'
        f'<div class="hz-history-item-heading"><code>{escape(row["Prediction"])}</code>'
        f'<span class="hz-history-status hz-status-{escape(row["Status"])}">'
        f"{escape(status_labels[row['Passport ID']])}"
        "</span></div>"
        f"<p>{escape(_t(lang, 'passport_id'))}: <span>{escape(row['Passport ID'])}</span></p>"
        f"<p>{escape(_t(lang, 'captured'))}: <span>{escape(row['Captured'])}</span></p>"
        f"<p>{escape(_t(lang, 'confirmed'))}: <span>{escape(row['Confirmed'])}</span></p>"
        f"<p>{escape(_t(lang, 'model'))}: <span>{escape(row['Model'])}</span></p>"
        f"<p>{escape(_t(lang, 'duration'))}: <span>{row['Time (ms)']:.1f} ms</span></p>"
        "</article>"
        for row in rows
    )
    st.html(
        f'<section class="hz-history-list" role="list" aria-label="{escape(_t(lang, "history_results"))}">'
        f"{history_cards}</section>"
    )
    if rows:
        table, selector = st.columns([1.1, 1])
        with table:
            csv_buffer = io.StringIO(newline="")
            writer = csv.DictWriter(csv_buffer, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
            st.download_button(
                _t(lang, "export_csv"),
                csv_buffer.getvalue(),
                file_name="hydrozero-session-history.csv",
                mime="text/csv",
                on_click="ignore",
            )
        with selector:
            chosen_id = st.selectbox(_t(lang, "select_record"), [row["id"] for row in filtered])
        chosen = next(row for row in filtered if row["id"] == chosen_id)
        with st.container(border=True, key="hz-history-passport"):
            st.markdown(f"### {_t(lang, 'passport')} · {chosen['id']}")
            _render_passport(chosen, lang)
    else:
        st.info(_t(lang, "history_no_match"))
