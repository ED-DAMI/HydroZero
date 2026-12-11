"""Composants visuels de l'application Streamlit HydroZero."""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.models.base import Reading


def apply_styles() -> None:
    """Applique les styles HydroZero sans remplacer les contrôles natifs."""
    st.markdown(
        """
        <style>
        :root { color-scheme: light; }
        .stApp { background: #f3f7f7; color: #183748; }
        .block-container { max-width: 1320px; padding-top: 2rem; padding-bottom: 3rem; }
        section[data-testid="stSidebar"] { background: #e8f1f1; }
        [data-testid="stMetric"] { background: #f5f9f9; border: 1px solid #d6e3e4;
          border-radius: 14px; padding: .8rem 1rem; }
        div.stButton > button[kind="primary"] { background: #087f8c; border-color: #087f8c; }
        div.stButton > button { border-radius: 10px; min-height: 2.7rem; }
        .hz-eyebrow { color: #087f8c; font-size: .82rem; font-weight: 700;
          letter-spacing: .1em; text-transform: uppercase; }
        .hz-subtitle { color: #536773; font-size: 1.05rem; margin-top: -.7rem; }
        .hz-digit { min-height: 95px; border: 1px solid #d7e3e5; border-radius: 14px;
          display: flex; flex-direction: column; align-items: center; justify-content: center;
          background: #f7faf9; }
        .hz-digit--review { background: #fff3d6; border-color: #d99b36; }
        .hz-digit-value { color: #123247; font-family: ui-monospace, Consolas, monospace;
          font-size: 2.45rem; font-weight: 700; line-height: 1.1; }
        .hz-digit-position { color: #536773; font-size: .72rem; margin-top: .35rem; }
        .hz-review-label { color: #805000; font-size: .72rem; font-weight: 700; }
        .hz-preview-note { background: #fff3d6; border: 1px solid #d99b36;
          border-radius: 12px; color: #654600; padding: .9rem 1rem; margin: .5rem 0 1rem; }
        .hz-muted { color: #536773; font-size: .88rem; }
        @media (max-width: 700px) {
          .block-container { padding-left: 1rem; padding-right: 1rem; }
          .hz-digit { min-height: 76px; }
          .hz-digit-value { font-size: 1.9rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def display_reading(
    reading: Reading,
    threshold: float = 0.6,
    *,
    preview: bool = False,
) -> None:
    """Rend une lecture en cinq positions, en séparant l'aperçu des sorties réelles."""
    st.subheader("3 · Lecture proposée")

    if preview:
        st.markdown(
            '<div class="hz-preview-note"><strong>Aperçu fictif.</strong> '
            "Cette valeur sert uniquement à tester l'interface; elle ne vient pas du modèle. "
            "Le chiffre signalé est simulé.</div>",
            unsafe_allow_html=True,
        )

    digit_columns = st.columns(5, gap="small")
    uncertain_positions: list[int] = []
    for position, (digit, score, column) in enumerate(
        zip(reading.text, reading.digit_confidences, digit_columns, strict=True), start=1
    ):
        needs_review = position == 3 if preview else score < threshold
        if needs_review:
            uncertain_positions.append(position)
        class_name = "hz-digit hz-digit--review" if needs_review else "hz-digit"
        state = '<span class="hz-review-label">À vérifier</span>' if needs_review else ""
        with column:
            st.markdown(
                f'<div class="{class_name}" aria-label="Chiffre {position}: {digit}'
                f'{", à vérifier" if needs_review else ""}">'
                f'<span class="hz-digit-value">{digit}</span>'
                f'<span class="hz-digit-position">Position {position}</span>{state}</div>',
                unsafe_allow_html=True,
            )

    if preview:
        st.caption("Scores de confiance indisponibles en mode aperçu.")
        st.warning("Le chiffre 3 est signalé uniquement pour illustrer l'état de revue.")
    else:
        metric_column, note_column = st.columns([1, 2])
        with metric_column:
            st.metric("Score global brut", f"{reading.confidence:.1%}")
        with note_column:
            st.caption(
                "Les scores du modèle ne sont pas calibrés et ne représentent pas une "
                "probabilité garantie de lecture correcte."
            )
        if uncertain_positions:
            positions = ", ".join(str(position) for position in uncertain_positions)
            st.warning(f"À vérifier · chiffre(s) sous le seuil expérimental : {positions}.")
        else:
            st.info("Lecture proposée · aucun chiffre n'est sous le seuil expérimental.")

        with st.expander("Détails des scores bruts"):
            st.write(
                " · ".join(
                    f"Chiffre {position}: {score:.1%}"
                    for position, score in enumerate(reading.digit_confidences, start=1)
                )
            )
