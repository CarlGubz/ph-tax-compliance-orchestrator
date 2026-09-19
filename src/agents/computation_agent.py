"""Agent 5 — Computation Agent.

Produces the estimated annual tax liability and the side-by-side regime savings.
All arithmetic is delegated to the deterministic engine; this agent only assembles
the result and records its assumptions.
"""

from __future__ import annotations

from langchain_core.messages import AIMessage

from ..config import get_settings
from ..engine import compare_regimes
from ..schemas import TaxComputation
from ..state import TaxComplianceState


def computation_agent_node(state: TaxComplianceState) -> dict:
    profile, regime = state["profile"], state["regime"]
    settings = get_settings()

    gross = profile.estimated_gross_annual or 0.0
    expenses = profile.estimated_deductible_expenses or 0.0
    is_vat = regime.business_tax == "vat"
    is_mixed = profile.registration_type == "mixed_income"

    result = compare_regimes(gross, expenses, is_vat, is_mixed)

    assumptions = [
        f"Gross annual income assumed at PHP {gross:,.0f}.",
        f"Deductible expenses assumed at PHP {expenses:,.0f}.",
        "Estimates exclude penalties, surcharges, and creditable withholding taxes.",
        f"Rates per configured tax year {settings.tax_year}; verify against current BIR issuances.",
    ]

    computation = TaxComputation(**result, assumptions=assumptions)

    return {
        "computation": computation,
        "messages": [AIMessage(content=(
            f"[Computation] Est. annual liability: "
            f"PHP {computation.estimated_total_annual_liability:,.0f} "
            f"({computation.recommended_regime})."
        ))],
    }
