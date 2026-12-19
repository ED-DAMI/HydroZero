"""Shared navigation shell and explicit availability routes for later modules."""
# ruff: noqa: E501 -- HTML fragments are kept readable as single semantic elements.

from __future__ import annotations

from html import escape

import streamlit as st

from app.ui.i18n import text
from app.ui.illustrations import drop_mark

PLANNED_PAGES = {
    "vision-lab": "vision_lab",
    "model-arena": "model_arena",
    "stress-lab": "stress_lab",
    "wheel-lab": "wheel_lab",
    "research": "research_link",
    "dataset": "dataset_link",
    "water": "water_link",
    "challenge": "challenge_link",
}


def _url(page: str, lang: str, fragment: str = "") -> str:
    suffix = f"#{fragment}" if fragment else ""
    return f"?page={page}&lang={lang}{suffix}"


def _page_link(page: str, label: str, lang: str, *, active: bool = False) -> str:
    current = ' aria-current="page"' if active else ""
    active_class = " is-active" if active else ""
    return (
        f'<a class="hz-nav-link{active_class}" href="{_url(page, lang)}"{current}>'
        f"{escape(label)}</a>"
    )


def _menu(
    title: str,
    children: tuple[tuple[str, str], ...],
    lang: str,
    *,
    active_page: str | None = None,
) -> str:
    active_class = " is-active" if any(page == active_page for page, _key in children) else ""

    def link(page: str, key: str) -> str:
        current = ' aria-current="page"' if page == active_page else ""
        return (
            f'<a href="{_url(page, lang)}"{current}>'
            f'{escape(text(lang, key))}<span aria-hidden="true">↗</span></a>'
        )

    links = "".join(
        link(page, key) for page, key in children
    )
    return (
        f'<details class="hz-nav-menu{active_class}"><summary>'
        f'{escape(title)} <span class="hz-chevron" aria-hidden="true">⌄</span>'
        f'</summary><div class="hz-dropdown">{links}</div></details>'
    )


def render_navigation(lang: str, active: str) -> None:
    """Render a responsive, keyboard-accessible white pill navigation bar."""
    active_overview = active == "overview"
    active_scan = active == "scan"
    active_history = active == "history"
    desktop_links = "".join(
        [
            _page_link("overview", text(lang, "overview"), lang, active=active_overview),
            _page_link("scan", text(lang, "smart_scan"), lang, active=active_scan),
            _page_link("history", text(lang, "history"), lang, active=active_history),
            _menu(
                text(lang, "ai_lab"),
                (
                    ("vision-lab", "vision_lab"),
                    ("model-arena", "model_arena"),
                    ("stress-lab", "stress_lab"),
                    ("wheel-lab", "wheel_lab"),
                ),
                lang,
                active_page=active,
            ),
            _menu(
                text(lang, "discovery"),
                (
                    ("research", "research_link"),
                    ("dataset", "dataset_link"),
                    ("water", "water_link"),
                    ("challenge", "challenge_link"),
                ),
                lang,
                active_page=active,
            ),
        ]
    )
    mobile_links = "".join(
        (
            _page_link("overview", text(lang, "overview"), lang, active=active_overview),
            _page_link("scan", text(lang, "smart_scan"), lang, active=active_scan),
            _page_link("history", text(lang, "history"), lang, active=active_history),
            f'<span class="hz-mobile-section-label">{escape(text(lang, "ai_lab"))}</span>',
            *(
                f'<a href="{_url(page, lang)}">{escape(text(lang, key))}</a>'
                for page, key in (
                    ("vision-lab", "vision_lab"),
                    ("model-arena", "model_arena"),
                    ("stress-lab", "stress_lab"),
                    ("wheel-lab", "wheel_lab"),
                )
            ),
            f'<span class="hz-mobile-section-label">{escape(text(lang, "discovery"))}</span>',
            *(
                f'<a href="{_url(page, lang)}">{escape(text(lang, key))}</a>'
                for page, key in (
                    ("research", "research_link"),
                    ("dataset", "dataset_link"),
                    ("water", "water_link"),
                    ("challenge", "challenge_link"),
                )
            ),
        )
    )
    lang_links = (
        f'<a class="{"is-current" if lang == "en" else ""}" href="{_url(active, "en")}" '
        'aria-label="English">EN</a><span aria-hidden="true">·</span>'
        f'<a class="{"is-current" if lang == "fr" else ""}" href="{_url(active, "fr")}" '
        'aria-label="Français">FR</a>'
    )
    markup = f"""
    <a class="hz-skip-link" href="#hz-main">Skip to content</a>
    <header class="hz-nav-wrap">
      <nav class="hz-nav" aria-label="HydroZero">
        <a class="hz-brand" href="{_url('overview', lang)}" aria-label="HydroZero · {escape(text(lang, 'overview'))}">
          <span class="hz-brand-mark">{drop_mark()}</span><span class="hz-wordmark">hydrozero<span>.</span></span>
        </a>
        <div class="hz-nav-links">{desktop_links}</div>
        <div class="hz-language" aria-label="Language">{lang_links}</div>
        <a class="hz-nav-cta" href="{_url('scan', lang)}">{escape(text(lang, 'cta'))}</a>
        <details class="hz-mobile-menu"><summary aria-label="Open navigation">☰</summary>
          <div class="hz-mobile-dropdown">{mobile_links}</div>
        </details>
      </nav>
    </header>
    """
    st.html(markup)
