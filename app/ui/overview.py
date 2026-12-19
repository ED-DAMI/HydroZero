"""Functional Clear Water homepage composed from reusable, provenance-labeled data."""
# ruff: noqa: E501 -- HTML templates keep their semantic elements together.

from __future__ import annotations

import textwrap
from html import escape

import streamlit as st

from app.ui.i18n import text
from app.ui.illustrations import meter_illustration, waves_illustration
from app.ui.overview_data import (
    AUDIT_PROVENANCE,
    DATASET,
    INTEGRITY_CHECKS,
    MODEL_VERSIONS,
    OFFICIAL_TEST,
    RECORDED_VALIDATION_EXAMPLE,
)


def _metric_card(value: str, label: str, provenance: str, tone: str, source: str) -> str:
    return (
        f'<div class="hz-metric hz-metric-{tone}" title="{escape(source)}">'
        f'<strong>{escape(value)}</strong><span>{escape(label)}</span>'
        f'<small>{escape(provenance)}</small></div>'
    )


def _page_href(page: str, lang: str) -> str:
    """Build an internal route without exposing session credentials in its URL."""
    return f"?page={page}&amp;lang={escape(lang)}"


def _version_card(version, index: int, lang: str) -> str:
    percent = max(0, min(100, version.exact_match))
    latest = index == len(MODEL_VERSIONS) - 1
    details = (
        f'<div class="hz-version-detail"><b>{escape(text(lang, "configuration"))}</b>'
        f'<span>ResNet18 · {escape(version.image_size)}</span>'
        f'<b>{escape(text(lang, "training"))}</b>'
        f'<span>{escape(version.epochs)} · best epoch {escape(version.selected_epoch)}</span>'
        f'<b>{escape(text(lang, "duration"))}</b>'
        f'<span>{escape(text(lang, "not_recorded"))}</span>'
        f'<b>{escape(text(lang, "source"))}</b>'
        f'<span>{escape(version.source)}</span>'
        f'<span class="hz-checkpoint-note">{escape(version.checkpoint)}</span></div>'
    )
    return f"""
    <details class="hz-version{' is-latest' if latest else ''}"
             title="{escape(version.version)} · {percent:.2f}% validation exact match · {escape(version.source)}">
      <summary aria-label="{escape(version.version)}: {percent:.2f}% validation exact match. Select for configuration details.">
        <span class="hz-bar-bg"><span class="hz-bar-fill" style="--bar-value:{percent}%">
          <span class="hz-bar-value">{percent:.2f}</span></span></span>
        <span class="hz-version-caption">
          <span class="hz-version-label">{escape(text(lang, 'version'))}{index + 1}</span>
          {f'<span class="hz-latest-label">· {escape(text(lang, "latest"))}</span>' if latest else ''}
        </span>
      </summary>
      {details}
    </details>
    """


def _integrity_card(lang: str) -> str:
    checks = "".join(
        f'<li><span>{escape(text(lang, key))}</span><b title="{escape(AUDIT_PROVENANCE)}">{value}</b></li>'
        for key, value in INTEGRITY_CHECKS
    )
    return f"""
    <article class="hz-card hz-integrity" aria-labelledby="hz-integrity-title">
      <div class="hz-card-heading">
        <div><h2 id="hz-integrity-title">{escape(text(lang, 'data_integrity'))}</h2>
        <p>{escape(text(lang, 'audit_subtitle'))}</p></div>
        <span class="hz-pill" title="{escape(AUDIT_PROVENANCE)}">{escape(text(lang, 'all_clear'))}</span>
      </div>
      <div class="hz-integrity-body">
        <div class="hz-integrity-ring" role="img" aria-label="{escape(text(lang, 'audit_ring_label'))}">
          <strong>4/4</strong><span>{escape(text(lang, 'checks_clean'))}</span>
        </div>
        <ul class="hz-integrity-list">{checks}</ul>
      </div>
      <p class="hz-caveat" title="{escape(AUDIT_PROVENANCE)}">{escape(text(lang, 'integrity_caveat'))}</p>
      <a class="hz-dataset-stamp" href="{_page_href('research', lang)}">{escape(text(lang, 'revised_dataset'))}</a>
    </article>
    """


def _lab_tiles(lang: str) -> str:
    tiles = (
        ("01", "vision-lab", "vision_lab", "vision"),
        ("02", "model-arena", "model_arena", "arena"),
        ("03", "stress-lab", "stress_lab", "stress"),
        ("04", "wheel-lab", "wheel_lab", "wheel"),
    )
    return "".join(
        f'<a class="hz-lab-tile hz-tile-{tone}" href="{_page_href(page, lang)}">'
        f'<span class="hz-tile-number">{number}</span><strong>{escape(text(lang, key))}</strong>'
        '<span class="hz-arrow" aria-hidden="true">↗</span></a>'
        for number, page, key, tone in tiles
    )


def _discovery_links(lang: str) -> str:
    links = (
        ("research", "research_link"),
        ("dataset", "dataset_link"),
        ("water", "water_link"),
        ("challenge", "challenge_link"),
    )
    return "".join(
        f'<a href="{_page_href(page, lang)}">{escape(text(lang, key))}'
        '<span aria-hidden="true">→</span></a>'
        for page, key in links
    )


def render_overview(lang: str) -> None:
    """Render the Phase 1 home page using the official Clear Water visual identity."""
    model_cards = "".join(
        _version_card(version, index, lang) for index, version in enumerate(MODEL_VERSIONS)
    )
    sample = RECORDED_VALIDATION_EXAMPLE
    reading = sample["prediction"]
    sample_copy = {
        "reading": reading,
        "image": sample["image"],
        "model": sample["model_label"],
        "epoch": sample["epoch"],
    }
    meter = meter_illustration(
        label=text(lang, "meter_aria").format(**sample_copy), reading=reading
    )
    waves = waves_illustration()
    hero = f"""
    <section class="hz-hero" aria-labelledby="hz-headline">
      <div class="hz-hero-copy">
        <span class="hz-eyebrow"><i aria-hidden="true"></i>{escape(text(lang, 'eyebrow'))}</span>
        <h1 id="hz-headline">{escape(text(lang, 'headline_a'))}<br>{escape(text(lang, 'headline_b'))}
          <span>{escape(text(lang, 'headline_digit'))}</span></h1>
        <span class="hz-coral-underline" aria-hidden="true"></span>
        <p class="hz-hero-description">{escape(text(lang, 'description'))}</p>
        <div class="hz-hero-actions">
          <a class="hz-button-primary" href="{_page_href('scan', lang)}">{escape(text(lang, 'explore'))}<span aria-hidden="true">↗</span></a>
          <a class="hz-button-secondary" href="{_page_href('history', lang)}">{escape(text(lang, 'history_button'))}</a>
        </div>
      </div>
      <div class="hz-hero-visual">
        <div class="hz-meter-halo" aria-hidden="true"></div>
        {meter}
        {_metric_card(OFFICIAL_TEST['digit_accuracy'], text(lang, 'digit_accuracy'), text(lang, 'recorded_short'), 'blue', OFFICIAL_TEST['provenance'])}
        {_metric_card(OFFICIAL_TEST['exact_match'], text(lang, 'exact_match'), text(lang, 'recorded_short'), 'aqua', OFFICIAL_TEST['provenance'])}
        {_metric_card(DATASET['five_digit_images'], text(lang, 'dataset_images'), text(lang, 'dataset_source'), 'coral', DATASET['source'] + ' ' + DATASET['revision'])}
      </div>
      <p class="hz-illustration-note">{escape(text(lang, 'illustration').format(**sample_copy))}</p>
      {waves}
    </section>
    """
    evolution = f"""
    <article class="hz-card hz-evolution" aria-labelledby="hz-evolution-title">
      <div class="hz-card-heading">
        <div><h2 id="hz-evolution-title">{escape(text(lang, 'model_evolution'))}</h2>
        <p>{escape(text(lang, 'model_subtitle'))}</p></div>
        <span class="hz-pill">{escape(text(lang, 'improvement'))}</span>
      </div>
      <div class="hz-chart" aria-label="Validation exact match by documented model version">{model_cards}</div>
      <p class="hz-chart-note">{escape(text(lang, 'validation_only'))}</p>
    </article>
    """
    labs = f"""
    <article class="hz-card hz-labs" aria-labelledby="hz-labs-title">
      <div class="hz-card-heading">
        <div><h2 id="hz-labs-title">{escape(text(lang, 'ai_title'))}</h2></div>
        <p class="hz-checkpoint">{escape(text(lang, 'checkpoint'))}</p>
      </div>
      <div class="hz-lab-grid">{_lab_tiles(lang)}</div>
    </article>
    """
    discovery = f"""
    <article class="hz-card hz-discovery" aria-labelledby="hz-discovery-title">
      <div class="hz-discovery-orb hz-orb-one" aria-hidden="true"></div>
      <div class="hz-discovery-orb hz-orb-two" aria-hidden="true"></div>
      <h2 id="hz-discovery-title">{escape(text(lang, 'discovery'))}</h2>
      <nav aria-label="{escape(text(lang, 'discovery'))}">{_discovery_links(lang)}</nav>
    </article>
    """
    markup = f"""
    <main id="hz-main" class="hz-overview" lang="{escape(lang)}">
      {hero}
      <div class="hz-page-grid hz-top-grid">{evolution}{_integrity_card(lang)}</div>
      <div class="hz-page-grid hz-bottom-grid">{labs}{discovery}</div>
      <footer class="hz-home-footer">
        <span>{escape(text(lang, 'platform_status'))}</span>
        <span>{escape(text(lang, 'simulation_note'))}</span>
      </footer>
    </main>
    """
    markup = textwrap.dedent(markup)
    markup = "\n".join(line.lstrip() for line in markup.splitlines())
    # Streamlit's st.html sanitizer strips embedded SVG data-URI images and their
    # surrounding wrapper. This template escapes every dynamic text/attribute above;
    # allow the documented SVG illustration and CSS animation to render intact.
    st.markdown(markup, unsafe_allow_html=True)
