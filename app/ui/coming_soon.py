"""Honest route targets for modules outside authorized Phase 1 scope."""

from __future__ import annotations

from html import escape

import streamlit as st

from app.ui.i18n import text


def render_coming_soon(page_title: str, lang: str) -> None:
    """Show a useful route target without implying that a future module exists."""
    st.html(
        f"""
        <main class="hz-future-page" lang="{escape(lang)}">
          <span class="hz-eyebrow"><i></i>{escape(text(lang, 'phase_one'))}</span>
          <h1>{escape(page_title)}</h1>
          <p>{escape(text(lang, 'future_title'))}</p>
          <p class="hz-future-copy">{escape(text(lang, 'future_copy'))}</p>
          <a class="hz-button-primary" href="?page=overview&amp;lang={escape(lang)}">
            {escape(text(lang, 'back_home'))}<span aria-hidden="true">↗</span>
          </a>
        </main>
        """,
    )
