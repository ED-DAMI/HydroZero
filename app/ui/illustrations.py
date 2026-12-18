"""Inline SVG assets for the original Clear Water meter illustration."""
# ruff: noqa: E501 -- SVG path data and attributes are embedded as single vector lines.

from __future__ import annotations

import base64
import math
from html import escape


def drop_mark() -> str:
    """Return a compact HydroZero drop mark as accessible inline SVG."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 48">'
        '<path d="M20 2C15 12 5 22 5 31a15 15 0 0 0 30 0C35 22 25 12 20 2Z" '
        'fill="#0D7C8F"/><path d="M13 31c0 4 2 7 6 8" fill="none" '
        'stroke="white" stroke-linecap="round" stroke-width="2.5" opacity=".75"/>'
        "</svg>"
    )
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{data}" alt="" aria-hidden="true">'


def _ticks(cx: float, cy: float) -> str:
    marks = []
    for index in range(96):
        angle = math.radians(index * 360 / 96 - 90)
        inner = 204 if index % 8 else 196
        outer = 213
        x1, y1 = cx + inner * math.cos(angle), cy + inner * math.sin(angle)
        x2, y2 = cx + outer * math.cos(angle), cy + outer * math.sin(angle)
        width = 2.6 if index % 8 == 0 else 1.6
        marks.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="#B9DDE7" stroke-width="{width}" stroke-linecap="round"/>'
        )
    return "".join(marks)


def meter_illustration(reading: str = "00427", label: str = "Water meter illustration") -> str:
    """Build a crisp vector meter; the reading is decorative and never a prediction."""
    digits = "".join(
        f'<rect x="{112 + index * 47}" y="211" width="42" height="60" rx="12" '
        f'fill="{("#F06E51" if index == 4 else "#124957")}"/>'
        f'<text x="{133 + index * 47}" y="252" text-anchor="middle" '
        'fill="#FFFFFF" font-family="ui-monospace,Consolas,monospace" '
        f'font-size="37" font-weight="800">{escape(char)}</text>'
        for index, char in enumerate(reading)
    )
    svg = f"""
    <svg class="hz-meter-svg" viewBox="0 0 500 500" role="img" aria-label="{escape(label)}"
         xmlns="http://www.w3.org/2000/svg">
      <defs>
        <filter id="meterShadow" x="-30%" y="-30%" width="160%" height="170%">
          <feDropShadow dx="0" dy="16" stdDeviation="12" flood-color="#0D5360" flood-opacity=".15"/>
        </filter>
        <linearGradient id="meterFace" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#EFF8FA"/>
        </linearGradient>
      </defs>
      <g filter="url(#meterShadow)">
        <circle cx="250" cy="250" r="222" fill="#0D7C8F"/>
        <circle cx="250" cy="250" r="211" fill="#FFFFFF"/>
        {_ticks(250, 250)}
        <circle cx="250" cy="250" r="174" fill="url(#meterFace)" stroke="#D9EBF0" stroke-width="2"/>
        <path d="M250 73c-8 17-23 32-23 47a23 23 0 0 0 46 0c0-15-15-30-23-47Z" fill="#0D7C8F"/>
        <text x="250" y="177" text-anchor="middle" fill="#5A7B86" font-size="13"
              font-family="Inter,Segoe UI,sans-serif" font-weight="700">m³</text>
        <rect x="92" y="195" width="316" height="92" rx="22" fill="#F4FBFC" stroke="#0D91A2"
              stroke-width="2.4" stroke-dasharray="8 8"/>
        <rect x="104" y="205" width="292" height="72" rx="19" fill="#0A2E3A"/>
        {digits}
        <path d="M111 247h278" stroke="#89D2D7" stroke-width="2" opacity=".85"/>
        <circle cx="250" cy="354" r="42" fill="#FFFFFF" stroke="#9CD2DF" stroke-width="3"/>
        <path d="M250 354l22 21" stroke="#F06E51" stroke-width="4" stroke-linecap="round"/>
        <circle cx="250" cy="354" r="5.5" fill="#0A2E3A"/>
      </g>
    </svg>
    """
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        f'<img class="hz-meter-svg" src="data:image/svg+xml;base64,{data}" '
        f'alt="{escape(label)}">'
    )


def waves_illustration() -> str:
    """Return three layered, gently animated water waves."""
    svg = """
    <svg class="hz-waves" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 150" preserveAspectRatio="none" aria-hidden="true">
      <path class="hz-wave hz-wave-back" d="M0 56C190 10 350 22 520 65s300 42 470 5 285-54 410-14v94H0Z" fill="#B9E0E9"/>
      <path class="hz-wave hz-wave-mid" d="M0 88c176-42 341-42 514-7s317 31 480-1 287-47 406-3v73H0Z" fill="#8FCBD8"/>
      <path class="hz-wave hz-wave-front" d="M0 117c178-25 352-30 525-8s320 27 486 6 284-37 389-8v43H0Z" fill="#208999"/>
    </svg>
    """
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="hz-waves" src="data:image/svg+xml;base64,{data}" alt="">'
