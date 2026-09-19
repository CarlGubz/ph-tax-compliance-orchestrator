"""Agent 2 — Regime Advisor.

Decides the income-tax regime (8% vs graduated) and business tax (VAT vs
percentage tax). Eligibility is enforced deterministically; the LLM produces the
human-readable rationale and warnings on top of a pre-computed comparison.
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from ..config import get_llm, get_settings
from ..engine import compare_regimes
from ..prompts import REGIME_ADVISOR_SYSTEM
from ..schemas import RegimeDecision
from ..state import TaxComplianceState


def regime_advisor_node(state: TaxComplianceState) -> dict:
    profile = state["profile"]
    settings = get_settings()

    gross = profile.estimated_gross_annual or 0.0
    expenses = profile.estimated_deductible_expenses or 0.0
    is_mixed = profile.registration_type == "mixed_income"

    # Deterministic eligibility: crossing the VAT threshold forces VAT and
    # removes the 8% option.
    must_vat = gross > settings.vat_threshold or bool(profile.is_vat_registered)

    comparison = compare_regimes(
        gross=gross, expenses=expenses, is_vat=must_vat, is_mixed_income=is_mixed
    )

    eligible = ["graduated"] + ([] if must_vat else ["8_percent"])
    business_tax = "vat" if must_vat else "percentage_tax"

    # Let the LLM explain the deterministic result and surface caveats.
    llm = get_llm().with_structured_output(RegimeDecision)
    decision: RegimeDecision = llm.invoke([
        SystemMessage(content=REGIME_ADVISOR_SYSTEM),
        HumanMessage(content=(
            f"Profile: {profile.model_dump()}\n"
            f"VAT threshold: PHP {settings.vat_threshold:,.0f}\n"
            f"Deterministic comparison: {comparison}\n"
            f"Eligible income-tax options: {eligible}\n"
            f"Required business tax: {business_tax}\n"
            "Recommend the income-tax regime that matches the comparison's "
            "'recommended_regime' and explain it."
        )),
    ])

    # Guardrail: never let the LLM override deterministic eligibility.
    if decision.income_tax_regime not in eligible:
        decision.income_tax_regime = comparison["recommended_regime"]
        decision.warnings.append("Adjusted to a deterministically eligible regime.")
    decision.business_tax = business_tax
    decision.eligible_income_tax_options = eligible

    return {
        "regime": decision,
        "messages": [AIMessage(
            content=f"[Regime Advisor] {decision.income_tax_regime} + {decision.business_tax}."
        )],
    }
