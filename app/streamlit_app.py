"""Streamlit router for the data-backed HydroZero application."""

from __future__ import annotations

from pathlib import Path

import streamlit as st
import yaml

from src.models.base import BaseReader

MODEL_NAMES = {
    "CNN multi-têtes": "cnn_multihead_strong_aspect_40ep",
    "CRNN + CTC": "crnn_ctc",
    "ViT multi-têtes": "vit_multihead",
    "ViT + requêtes": "vit_queries",
    "TrOCR-small": "trocr_small",
}


def _reader_for(name: str) -> tuple[BaseReader | None, str]:
    """Load a real reader only when its trained checkpoint and config exist."""
    model_name = MODEL_NAMES[name]
    weights = Path("models") / f"{model_name}.pt"
    if not weights.is_file():
        return None, f"Aucun checkpoint entraîné trouvé pour {model_name}."

    config_path = Path("configs") / f"{model_name}.yaml"
    if not config_path.is_file():
        return None, f"La configuration du modèle est introuvable : {config_path}."
    from src.models.factory import build_reader

    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    reader = build_reader(config, checkpoint_loaded=True)
    reader.load(weights)
    return reader, ""


def main() -> None:
    """Route every implemented page or show an explicit unavailable state."""
    from app.ui.coming_soon import render_coming_soon
    from app.ui.i18n import text
    from app.ui.model_arena import render_model_arena
    from app.ui.navigation import PLANNED_PAGES, render_navigation
    from app.ui.overview import render_overview
    from app.ui.session_store import current_session_id
    from app.ui.smart_scan import render_reading_history, render_smart_scan
    from app.ui.stress_lab import render_stress_lab
    from app.ui.theme import apply_clear_water_styles
    from app.ui.vision_lab import render_vision_lab
    from app.ui.wheel_lab import render_wheel_lab

    st.set_page_config(
        page_title="HydroZero · Every drop. Every digit.",
        page_icon="💧",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    page = str(st.query_params.get("page", "overview"))
    lang = str(st.query_params.get("lang", "en"))
    if lang not in {"en", "fr"}:
        lang = "en"
    known_pages = {"overview", "scan", "history", *PLANNED_PAGES}
    if page not in known_pages:
        page = "overview"

    session_id = current_session_id()
    apply_clear_water_styles(hide_sidebar=True)
    render_navigation(lang, active=page)
    if page == "overview":
        render_overview(lang)
    elif page == "scan":
        render_smart_scan(lang, session_id)
    elif page == "history":
        render_reading_history(lang, session_id)
    elif page == "vision-lab":
        render_vision_lab(lang)
    elif page == "model-arena":
        render_model_arena(lang)
    elif page == "stress-lab":
        render_stress_lab(lang)
    elif page == "wheel-lab":
        render_wheel_lab(lang)
    else:
        render_coming_soon(text(lang, PLANNED_PAGES[page]), lang)


if __name__ == "__main__":
    main()
