"""Agent 4 — Deadline Agent.

Builds the compliance calendar for the required forms. Dates are computed
deterministically from statutory rules; the engine handles year rollovers
(e.g. the annual return due the following April).
"""

from __future__ import annotations

from langchain_core.messages import AIMessage

from ..config import get_settings
from ..engine import build_calendar
from ..state import TaxComplianceState


def deadline_agent_node(state: TaxComplianceState) -> dict:
    year = get_settings().tax_year
    codes = [f.form_code for f in state["forms"]]
    calendar = build_calendar(codes, year)

    upcoming = [e for e in calendar if 0 <= e.days_until_due <= 30]
    note = f"[Deadline Agent] {len(calendar)} filings mapped for {year}."
    if upcoming:
        note += f" {len(upcoming)} due within 30 days."

    return {
        "calendar": calendar,
        "messages": [AIMessage(content=note)],
    }
