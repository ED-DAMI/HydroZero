"""Bridge a private per-tab key from sessionStorage into Streamlit state."""

from __future__ import annotations

from pathlib import Path

import streamlit.components.v1 as components

_component = components.declare_component(
    "hydrozero_browser_session_key",
    path=str(Path(__file__).with_name("browser_session_component")),
)


def browser_session_key() -> str | None:
    """Return the opaque key stored in this browser tab's sessionStorage."""
    value = _component(default=None, key="hydrozero-browser-session-key")
    return value if isinstance(value, str) else None
