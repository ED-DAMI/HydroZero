"""Bounded in-memory records keyed to the current Streamlit browser session."""

from __future__ import annotations

import re
import secrets
import threading
from collections import OrderedDict
from typing import Any

import streamlit as st

from app.ui.browser_session import browser_session_key

MAX_SESSIONS = 128
MAX_RECORDS_PER_SESSION = 30
_SESSION_STATE_KEY = "_hydrozero_private_session_key"
_lock = threading.RLock()
_sessions: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()


def current_session_id() -> str:
    """Return this tab's random sessionStorage key, never a URL credential.

    Ignore and remove legacy ``?sid=`` values so copied or guessed URLs cannot
    select another browser session's in-memory reading history.
    """
    # Mutating Streamlit's query-param proxy triggers a rerun. Only remove a
    # legacy value when one is present; an unconditional pop can keep rerunning
    # some Streamlit versions even when the URL is already clean.
    if "sid" in st.query_params:
        st.query_params.pop("sid")
    browser_candidate = browser_session_key()
    if isinstance(browser_candidate, str) and re.fullmatch(r"[0-9a-f]{32}", browser_candidate):
        st.session_state[_SESSION_STATE_KEY] = browser_candidate
        return browser_candidate

    candidate = st.session_state.get(_SESSION_STATE_KEY)
    if not isinstance(candidate, str) or len(candidate) != 32:
        candidate = secrets.token_hex(16)
        st.session_state[_SESSION_STATE_KEY] = candidate
    return candidate


def _touch(session_id: str) -> list[dict[str, Any]]:
    records = _sessions.setdefault(session_id, [])
    _sessions.move_to_end(session_id)
    while len(_sessions) > MAX_SESSIONS:
        _sessions.popitem(last=False)
    return records


def list_readings(session_id: str) -> list[dict[str, Any]]:
    """Return this app session's most-recent-first reading records."""
    with _lock:
        return list(_touch(session_id))


def add_reading(session_id: str, record: dict[str, Any]) -> None:
    """Add a passport and enforce the per-session record limit."""
    with _lock:
        records = _touch(session_id)
        records.insert(0, record)
        del records[MAX_RECORDS_PER_SESSION:]


def get_reading(session_id: str, passport_id: str | None) -> dict[str, Any] | None:
    """Find a passport in the current in-memory session."""
    if not passport_id:
        return None
    with _lock:
        return next(
            (record for record in _touch(session_id) if record.get("id") == passport_id), None
        )
