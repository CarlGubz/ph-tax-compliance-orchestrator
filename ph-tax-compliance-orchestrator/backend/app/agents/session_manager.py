"""
In-memory session/thread management for the orchestrator.

Microsoft Agent Framework represents multi-turn conversation state as an
``AgentThread``. This module keeps one thread per ``session_id`` so a
chat UI can maintain context across turns without the client having to
resend full history. For production multi-instance deployments, swap
the in-memory dict below for a Redis-backed (or DB-backed) store keyed
by session_id — the interface (get_or_create_thread / drop_session)
is intentionally small so that swap is a one-file change.
"""

from __future__ import annotations

import threading
from typing import Optional

from agent_framework import Agent

_lock = threading.Lock()
_threads: dict[str, object] = {}
_orchestrator: Optional[Agent] = None


def get_orchestrator() -> Agent:
    global _orchestrator
    if _orchestrator is None:
        with _lock:
            if _orchestrator is None:
                from app.agents.orchestrator import build_orchestrator
                _orchestrator = build_orchestrator()
    return _orchestrator


def get_or_create_thread(session_id: str):
    with _lock:
        thread = _threads.get(session_id)
        if thread is None:
            thread = get_orchestrator().create_session()
            _threads[session_id] = thread
        return thread


def drop_session(session_id: str) -> bool:
    with _lock:
        return _threads.pop(session_id, None) is not None


def active_session_count() -> int:
    with _lock:
        return len(_threads)
