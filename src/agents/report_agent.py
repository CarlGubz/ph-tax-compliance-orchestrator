"""Agent 6 — Report Agent.

Synthesises the full state into a clear, taxpayer-friendly summary. Uses the LLM
for natural language (English or Taglish) but is fed only pre-computed figures.
Falls back to a deterministic template if the LLM call fails.
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from ..config import get_llm
from ..prompts import REPORT_SYSTEM
from ..state import TaxComplianceState


def _fallback(state: TaxComplianceState) -> str:
    r, c = state["regime"], state["computation"]
    lines = [
        "TAX COMPLIANCE SUMMARY",
        f"- Regime: {r.income_tax_regime} income tax + {r.business_tax}",
        f"- Estimated annual liability: PHP {c.estimated_total_annual_liability:,.0f}",
        "- Required forms: " + ", ".join(f.form_code for f in state["forms"]),
        "- Deadlines:",
    ]
    lines += [f"    {e.form_code} {e.period}: {e.due_date}" for e in state["calendar"]]
    lines.append("\nThis is guidance, not official tax advice. Confirm with your RDO or a CPA.")
    return "\n".join(lines)


def report_agent_node(state: TaxComplianceState) -> dict:
    payload = {
        "language": state.get("language", "en"),
        "profile": state["profile"].model_dump(),
        "regime": state["regime"].model_dump(),
        "forms": [f.model_dump() for f in state["forms"]],
        "calendar": [e.model_dump() for e in state["calendar"]],
        "computation": state["computation"].model_dump(),
    }

    try:
        report = get_llm().invoke([
            SystemMessage(content=REPORT_SYSTEM),
            HumanMessage(content=f"Compose the report from this data:\n{payload}"),
        ]).content
    except Exception:  # pragma: no cover - resilience path
        report = _fallback(state)

    return {
        "report": report,
        "messages": [AIMessage(content="[Report] Final compliance summary generated.")],
    }
