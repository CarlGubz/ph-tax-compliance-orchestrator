"""Agent 1 — Profiler.

Turns messy free-text intake (English / Filipino / Taglish) into a validated
`TaxpayerProfile`. Flags for human review when confidence is low or critical
fields are missing.
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from ..config import get_llm, get_settings
from ..prompts import PROFILER_SYSTEM
from ..schemas import TaxpayerProfile
from ..state import TaxComplianceState


def profiler_node(state: TaxComplianceState) -> dict:
    llm = get_llm().with_structured_output(TaxpayerProfile)
    profile: TaxpayerProfile = llm.invoke(
        [SystemMessage(content=PROFILER_SYSTEM), HumanMessage(content=state["raw_input"])]
    )

    floor = get_settings().review_confidence_floor
    needs_review = profile.confidence < floor or bool(profile.missing_fields)

    msg = (
        f"[Profiler] {profile.registration_type} — {profile.business_activity} "
        f"(confidence {profile.confidence:.0%})."
    )
    if needs_review:
        msg += f" Needs human review: {', '.join(profile.missing_fields) or 'low confidence'}."

    return {
        "profile": profile,
        "needs_human_review": needs_review,
        "messages": [AIMessage(content=msg)],
    }
