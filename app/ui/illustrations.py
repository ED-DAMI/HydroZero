"""Sanitizer-safe Clear Water illustrations made from semantic HTML and CSS."""

from __future__ import annotations

from html import escape


def drop_mark() -> str:
    """Return a compact decorative water-drop mark."""
    return (
        '<span class="hz-drop-mark" aria-hidden="true">'
        '<span></span></span>'
    )


def meter_illustration(
    label: str = "Decorative water meter illustration; no reading",
    reading: str | None = None,
) -> str:
    """Build a CSS meter illustration, optionally showing a verified reading."""
    if reading is not None and (len(reading) != 5 or not reading.isdigit()):
        raise ValueError("A meter reading must contain exactly five digits.")
    wheels = "".join(
        f'<span class="hz-meter-digit{" is-coral" if index == 4 else ""}">{escape(digit)}</span>'
        for index, digit in enumerate(reading or "     ")
    )
    return (
        f'<div class="hz-meter-stage" role="img" aria-label="{escape(label)}">'
        '<span class="hz-meter-ticks" aria-hidden="true"></span>'
        '<span class="hz-meter-face" aria-hidden="true"></span>'
        '<span class="hz-meter-drop" aria-hidden="true"></span>'
        '<span class="hz-meter-unit" aria-hidden="true">m³</span>'
        '<span class="hz-meter-display-overlay" aria-hidden="true">'
        f'{wheels}<span class="hz-meter-scan-line"></span></span>'
        '<span class="hz-meter-gauge" aria-hidden="true"><i></i></span></div>'
    )


def waves_illustration() -> str:
    """Return three layered CSS waves that survive Streamlit HTML sanitization."""
    return (
        '<div class="hz-waves" aria-hidden="true">'
        '<span class="hz-wave hz-wave-back"></span>'
        '<span class="hz-wave hz-wave-mid"></span>'
        '<span class="hz-wave hz-wave-front"></span></div>'
    )
