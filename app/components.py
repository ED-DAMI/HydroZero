"""Composants de présentation pour l'application Streamlit."""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.models.base import Reading
from src.postprocessing.confidence import review_message


def display_reading(image: Any, reading: Reading, threshold: float = 0.6) -> None:
    """Affiche côte à côte la photo et la lecture, avec avertissement de confiance."""
    image_column, result_column = st.columns(2)
    with image_column:
        st.subheader("Image soumise")
        st.image(image, use_container_width=True)
    with result_column:
        st.subheader("Index prédit")
        st.markdown(f"# `{reading.text}`")
        st.metric("Confiance globale", f"{reading.confidence:.1%}")
        st.caption("Confiance par chiffre")
        st.write(" · ".join(f"{score:.0%}" for score in reading.digit_confidences))
        warning = review_message(reading.confidence, threshold)
        if warning:
            st.warning(warning)
