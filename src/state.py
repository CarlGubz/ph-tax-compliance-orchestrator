"""The single shared state object that flows through the LangGraph.

Every node receives the full state and returns a *partial* update. Fields start
as ``None`` and are filled in by the agent responsible for them; the supervisor
reads which fields are populated to decide what runs next.
"""

from __future__ import annotations

from typing import Annotated, List, Optional, TypedDict

from langgraph.graph.message import add_messages

from .schemas import (
    CalendarEntry,
    FormRequirement,
    RegimeDecision,
    TaxComputation,
    TaxpayerProfile,
)


class TaxComplianceState(TypedDict, total=False):
    # --- Inputs ---
    raw_input: str                      # free-text description of the taxpayer's situation
    language: str                       # "en" or "taglish" for the final report

    # --- Agent outputs (populated as the graph progresses) ---
    profile: Optional[TaxpayerProfile]
    regime: Optional[RegimeDecision]
    forms: Optional[List[FormRequirement]]
    calendar: Optional[List[CalendarEntry]]
    computation: Optional[TaxComputation]
    report: Optional[str]

    # --- Control channel ---
    needs_human_review: bool
    errors: List[str]

    # --- Conversation trace (append-only, reducer-merged) ---
    messages: Annotated[list, add_messages]
