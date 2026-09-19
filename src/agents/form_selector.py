"""Agent 3 — Form Selector.

Deterministically maps the chosen regime + profile to the exact set of BIR forms.
Pure lookup against the knowledge base — no LLM, no ambiguity.
"""

from __future__ import annotations

from typing import List

from langchain_core.messages import AIMessage

from ..knowledge import FORMS
from ..schemas import FormRequirement, RegimeDecision, TaxpayerProfile
from ..state import TaxComplianceState


def _select_form_codes(profile: TaxpayerProfile, regime: RegimeDecision) -> List[str]:
    codes: List[str] = []

    # Income tax
    if regime.income_tax_regime == "8_percent":
        codes += ["1701Q", "1701A"]
    else:  # graduated
        annual = "1701" if profile.registration_type == "mixed_income" else "1701A"
        codes += ["1701Q", annual]

    # Business tax
    if regime.business_tax == "vat":
        codes.append("2550Q")
    elif regime.business_tax == "percentage_tax":
        codes.append("2551Q")

    # De-duplicate while preserving order
    return list(dict.fromkeys(codes))


def form_selector_node(state: TaxComplianceState) -> dict:
    profile, regime = state["profile"], state["regime"]
    codes = _select_form_codes(profile, regime)

    forms = [
        FormRequirement(
            form_code=code,
            form_name=FORMS[code]["name"],
            frequency=FORMS[code]["frequency"],  # type: ignore[arg-type]
            purpose=FORMS[code]["purpose"],
        )
        for code in codes
    ]

    return {
        "forms": forms,
        "messages": [AIMessage(content=f"[Form Selector] Required forms: {', '.join(codes)}.")],
    }
