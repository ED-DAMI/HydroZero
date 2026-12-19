"""Bounded in-memory records keyed by an opaque HydroZero browser-session token."""

from __future__ import annotations

import re
import secrets
import threading
from collections import OrderedDict
from typing import Any

import streamlit as st

MAX_SESSIONS = 128
MAX_RECORDS_PER_SESSION = 30
_SESSION_ID = re.compile(r"^[0-9a-f]{32}$")
_lock = threading.RLock()
_sessions: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()


def current_session_id() -> str:
    """Return the validated URL session token, creating one on first visit."""
    candidate = str(st.query_params.get("sid", ""))
    if not _SESSION_ID.fullmatch(candidate):
        candidate = secrets.token_hex(16)
        st.query_params["sid"] = candidate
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
