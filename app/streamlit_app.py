"""Interface Streamlit de lecture et de vérification des compteurs HydroZero."""

from __future__ import annotations

import hashlib
import io
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pandas as pd
import streamlit as st
import yaml
from PIL import Image, ImageOps, UnidentifiedImageError

from app.components import apply_styles, display_reading
from src.models.base import BaseReader, Reading

MODEL_NAMES = {
    "CNN multi-têtes": "cnn_multihead",
    "CRNN + CTC": "crnn_ctc",
    "ViT multi-têtes": "vit_multihead",
    "ViT + requêtes": "vit_queries",
    "TrOCR-small": "trocr_small",
}
NO_SELECTION = "—"


def _example_paths() -> list[str]:
    """Retourne les images de test présentes localement, sans afficher leurs labels."""
    csv_path = Path("data/splits/test.csv")
    if not csv_path.is_file():
        return []
    try:
        paths = pd.read_csv(csv_path, dtype={"image_path": str}, keep_default_na=False)[
            "image_path"
        ].tolist()
    except (OSError, KeyError, pd.errors.ParserError):
        return []
    return [path for path in paths if Path(path).is_file()]


def _reader_for(name: str) -> tuple[BaseReader | None, str]:
    """Charge un lecteur réel; l'absence de poids reste un état explicite."""
    model_name = MODEL_NAMES[name]
    weights = Path("models") / f"{model_name}.pt"
    if not weights.is_file():
        return None, f"Aucun checkpoint entraîné trouvé pour {model_name}."

    config_path = Path("configs") / f"{model_name}.yaml"
    if not config_path.is_file():
        return None, f"La configuration du modèle est introuvable : {config_path}."
    from src.models.factory import build_reader

    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    reader = build_reader(config)
    reader.load(weights)
    return reader, ""


def _decode_image(data: bytes) -> np.ndarray:
    """Décode une image en RGB et respecte son orientation EXIF."""
    with Image.open(io.BytesIO(data)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
        return np.asarray(image).copy()


def _preview_meter_image() -> np.ndarray:
    """Construit une illustration décorative afin de tester l'interface sans dataset."""
    canvas = np.full((620, 980, 3), (242, 247, 247), dtype=np.uint8)
    cv2.rectangle(canvas, (135, 72), (845, 548), (223, 232, 232), thickness=-1)
    cv2.rectangle(canvas, (176, 112), (804, 506), (250, 251, 248), thickness=-1)
    cv2.putText(
        canvas, "HYDROZERO / UI PREVIEW", (220, 176), cv2.FONT_HERSHEY_SIMPLEX,
        0.85, (107, 83, 73), 2, cv2.LINE_AA,
    )
    cv2.rectangle(canvas, (215, 222), (765, 417), (223, 239, 229), thickness=-1)
    cv2.putText(
        canvas, "METER INDEX m3", (250, 278), cv2.FONT_HERSHEY_SIMPLEX,
        0.7, (115, 103, 83), 2, cv2.LINE_AA,
    )
    for position, digit in enumerate("00427"):
        cv2.putText(
            canvas, digit, (255 + position * 94, 382), cv2.FONT_HERSHEY_SIMPLEX,
            3.1, (71, 55, 24), 5, cv2.LINE_AA,
        )
    cv2.circle(canvas, (733, 348), 16, (43, 139, 197), thickness=-1)
    cv2.putText(
        canvas, "ILLUSTRATION ONLY", (365, 468), cv2.FONT_HERSHEY_SIMPLEX,
        0.65, (107, 83, 73), 2, cv2.LINE_AA,
    )
    return cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)


def _append_decision(job: dict[str, Any], decision: str, final_text: str) -> None:
    """Ajoute une décision au journal local de la session en cours."""
    history = st.session_state.setdefault("hz_history", [])
    history.append(
        {
            "Image": job["source_label"],
            "Proposition": job["reading"].text,
            "Valeur finale": final_text or "—",
            "Décision": decision,
            "Mode": "Aperçu fictif" if job["preview"] else "Modèle",
            "Heure": datetime.now().astimezone().strftime("%H:%M:%S"),
        }
    )
    job["status"] = decision
    job["final_text"] = final_text


def _render_decision_panel(job: dict[str, Any]) -> None:
    """Affiche la confirmation, la correction ou le rejet de la proposition."""
    reading: Reading = job["reading"]
    st.subheader("4 · Vérifier et décider")

    if job["status"] in {"accepted", "corrected", "rejected"}:
        decision_copy = {
            "accepted": "Lecture acceptée",
            "corrected": "Correction enregistrée",
            "rejected": "Lecture rejetée",
        }
        st.success(decision_copy[job["status"]])
        if job["status"] == "corrected":
            st.write(f"Proposition initiale : **`{reading.text}`**")
            st.write(f"Valeur corrigée : **`{job['final_text']}`**")
        elif job["status"] == "accepted":
            st.write(f"Valeur confirmée : **`{job['final_text']}`**")
        else:
            st.caption("Cette proposition a été conservée dans le journal comme rejetée.")
        return

    if job.get("editing", False):
        st.caption("La proposition reste visible ci-dessus; modifiez chaque position si besoin.")
        version = job.get("edit_version", 0)
        widget_keys = [f"hz-edit-{job['id']}-{version}-{i}" for i in range(5)]
        with st.form(f"hz-correction-{job['id']}-{version}"):
            digit_columns = st.columns(5, gap="small")
            for position, (digit, column, widget_key) in enumerate(
                zip(reading.text, digit_columns, widget_keys, strict=True), start=1
            ):
                with column:
                    st.selectbox(
                        f"Chiffre {position}",
                        options=list("0123456789"),
                        index=int(digit),
                        key=widget_key,
                    )
            save = st.form_submit_button("Enregistrer la correction", type="primary")
        cancel = st.button("Annuler la correction", key=f"hz-cancel-{job['id']}-{version}")
        if save:
            corrected = "".join(st.session_state[key] for key in widget_keys)
            _append_decision(job, "corrected", corrected)
            job["editing"] = False
            st.rerun()
        if cancel:
            job["editing"] = False
            job["edit_version"] = version + 1
            st.rerun()
        return

    accept_column, correct_column, reject_column = st.columns(3)
    with accept_column:
        accept = st.button("Accepter", type="primary", key=f"hz-accept-{job['id']}")
    with correct_column:
        correct = st.button("Corriger", key=f"hz-correct-{job['id']}")
    with reject_column:
        reject = st.button("Rejeter", key=f"hz-reject-{job['id']}")

    if accept:
        _append_decision(job, "accepted", reading.text)
        st.rerun()
    if correct:
        job["editing"] = True
        st.rerun()
    if reject:
        _append_decision(job, "rejected", "")
        st.rerun()


def _render_history() -> None:
    """Affiche le journal temporaire de la session."""
    st.subheader("Historique de la session")
    history = st.session_state.get("hz_history", [])
    if not history:
        st.caption("Les lectures acceptées, corrigées ou rejetées apparaîtront ici.")
        return
    st.caption(f"{len(history)} décision(s) · journal conservé dans cette session uniquement")
    st.dataframe(pd.DataFrame(history), hide_index=True, width="stretch")


def main() -> None:
    """Construit l'interface de lecture et de vérification des compteurs."""
    st.set_page_config(page_title="HydroZero · Lecture de compteur", layout="wide")
    apply_styles()
    st.markdown('<p class="hz-eyebrow">HydroZero · Lecture vérifiable</p>', unsafe_allow_html=True)
    st.title("Lecture du compteur d'eau")
    st.markdown(
        '<p class="hz-subtitle">Reconnaissance assistée · chaque lecture reste vérifiable</p>',
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.header("Configuration")
        model_label = st.selectbox("Modèle", list(MODEL_NAMES))
        threshold = st.slider(
            "Seuil expérimental de revue", min_value=0.0, max_value=1.0, value=0.6, step=0.05
        )
        show_attention = st.checkbox("Afficher les cartes d'attention ViT")
        preview_mode = st.checkbox("Aperçu de l'interface · résultat fictif")
        st.caption("Les scores affichés sont bruts et ne sont pas calibrés.")
        if preview_mode:
            st.warning("L'aperçu n'utilise pas le modèle et ne mesure aucune performance.")

    st.subheader("1 · Choisir une image")
    upload_column, example_column = st.columns([1.15, 1])
    with upload_column:
        uploaded = st.file_uploader(
            "Déposer ou parcourir une image",
            type=["jpg", "jpeg", "png", "bmp"],
            help="Formats acceptés : JPG, JPEG, PNG et BMP.",
        )
    examples = _example_paths()
    with example_column:
        selected_example = st.selectbox(
            "Ou charger un exemple du split de test",
            [NO_SELECTION, *examples],
            format_func=lambda path: NO_SELECTION if path == NO_SELECTION else Path(path).name,
            disabled=uploaded is not None,
        )

    image: Any | None = None
    source_label = ""
    source_id = ""
    image_error = ""

    if uploaded is not None:
        upload_bytes = uploaded.getvalue()
        try:
            image = _decode_image(upload_bytes)
            source_label = uploaded.name
            source_id = hashlib.sha256(upload_bytes).hexdigest()
        except (UnidentifiedImageError, OSError, ValueError):
            image_error = "Le fichier sélectionné ne peut pas être lu comme une image valide."
    elif selected_example != NO_SELECTION:
        example_path = Path(selected_example)
        try:
            example_bytes = example_path.read_bytes()
            image = _decode_image(example_bytes)
            source_label = example_path.name
            source_id = str(example_path.resolve())
        except (UnidentifiedImageError, OSError, ValueError):
            image_error = "L'image de test sélectionnée est introuvable ou illisible."
    elif preview_mode:
        image = _preview_meter_image()
        source_label = "Illustration HydroZero"
        source_id = "built-in-ui-preview"

    if image_error:
        st.error(image_error)
        _render_history()
        return

    if image is None:
        st.info("Ajoutez une photo ou choisissez un exemple pour commencer.")
        if not examples:
            st.caption("Aucun exemple local n'est disponible; vous pouvez téléverser votre propre image.")
        _render_history()
        return

    job_key = f"{source_id}:{MODEL_NAMES[model_label]}:{int(preview_mode)}"
    existing_job = st.session_state.get("hz_job")
    if existing_job is not None and existing_job.get("key") == job_key:
        job: dict[str, Any] | None = existing_job
    else:
        job = None

    image_column, result_column = st.columns([1.15, 1], gap="large")
    with image_column:
        with st.container(border=True):
            st.subheader("2 · Image du compteur")
            st.image(image, width="stretch")
            st.caption(source_label)
            button_text = "Afficher l'aperçu fictif" if preview_mode else "Lancer la lecture"
            run_reading = st.button(button_text, type="primary", key=f"hz-run-{job_key}")

    if run_reading:
        new_job: dict[str, Any] = {
            "id": uuid.uuid4().hex[:10],
            "key": job_key,
            "source_label": source_label,
            "preview": preview_mode,
            "status": "proposed",
            "editing": False,
            "edit_version": 0,
        }
        if preview_mode:
            # Static, clearly-labelled sample output lets the review controls be exercised
            # before weights or the large dataset are available.
            new_job["reading"] = Reading("00427", [0.0] * 5, 0.0)
        else:
            with st.spinner("Analyse de l'image…"):
                try:
                    reader, notice = _reader_for(model_label)
                    if reader is None:
                        new_job.update(status="unavailable", message=notice)
                    else:
                        from src.inference.pipeline import MeterReadingPipeline

                        new_job["reading"] = MeterReadingPipeline(reader=reader).read(image)
                        if show_attention and hasattr(reader, "attention_maps"):
                            attention = getattr(reader, "attention_maps")
                            if attention is not None:
                                new_job["attention_image"] = (
                                    attention[0].mean(dim=0).detach().cpu().numpy()
                                )
                except Exception as error:  # Surface a safe recovery path; details stay collapsed.
                    new_job.update(
                        status="error",
                        message="La lecture n'a pas pu être terminée. Réessayez ou choisissez une autre image.",
                        detail=f"{type(error).__name__}: {error}",
                    )
        st.session_state["hz_job"] = new_job
        job = new_job

    with result_column:
        with st.container(border=True):
            if job is None:
                st.subheader("3 · Lecture proposée")
                st.caption("Lancez une lecture pour afficher le résultat et les options de vérification.")
            elif job["status"] == "unavailable":
                st.subheader("3 · Modèle indisponible")
                st.warning(job["message"])
                st.info("Aucune prédiction n'a été produite. Chargez un checkpoint entraîné ou utilisez l'aperçu fictif.")
            elif job["status"] == "error":
                st.subheader("3 · Lecture interrompue")
                st.error(job["message"])
                with st.expander("Détails techniques"):
                    st.code(job.get("detail", "Erreur inconnue"))
            else:
                display_reading(job["reading"], threshold, preview=job["preview"])
                _render_decision_panel(job)

    if job is not None and job.get("attention_image") is not None:
        st.subheader("Cartes d'attention")
        st.image(job["attention_image"], caption="Attention moyenne du modèle")

    _render_history()


if __name__ == "__main__":
    main()
