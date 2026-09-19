"""Deterministic computation engine.

Design rule of this project: **the LLM never does arithmetic.** Money and
deadlines are computed here in plain Python so results are exact, testable, and
auditable. Agents call these functions and let the LLM explain the numbers.
"""

from __future__ import annotations

from datetime import date
from typing import List, Optional

from .config import get_settings
from .knowledge import DEADLINES, GRADUATED_BRACKETS
from .schemas import CalendarEntry


# --------------------------------------------------------------------------
# Income tax
# --------------------------------------------------------------------------
def graduated_income_tax(taxable_income: float) -> float:
    """Progressive income tax under the graduated table."""
    if taxable_income <= 0:
        return 0.0
    for bracket in reversed(GRADUATED_BRACKETS):
        if taxable_income > bracket["floor"]:
            return bracket["base"] + (taxable_income - bracket["floor"]) * bracket["rate"]
    return 0.0


def eight_percent_tax(gross_receipts: float, is_mixed_income: bool = False) -> float:
    """8% flat option, in lieu of graduated income tax AND percentage tax.

    The PHP 250,000 allowance applies only to purely self-employed/professional
    earners; for mixed-income earners it is already consumed by compensation.
    """
    s = get_settings()
    allowance = 0.0 if is_mixed_income else s.eight_percent_allowance
    return max(0.0, gross_receipts - allowance) * s.eight_percent_rate


# --------------------------------------------------------------------------
# Business tax
# --------------------------------------------------------------------------
def percentage_tax(gross_receipts: float) -> float:
    return gross_receipts * get_settings().percentage_tax_rate


def vat_due(gross_sales: float, vatable_purchases: float) -> float:
    """Net VAT = output VAT − input VAT (floored at zero for an estimate)."""
    rate = get_settings().vat_rate
    return max(0.0, gross_sales * rate - vatable_purchases * rate)


# --------------------------------------------------------------------------
# Compliance calendar
# --------------------------------------------------------------------------
def _resolve_date(year: int, spec: tuple) -> date:
    month, day = spec[0], spec[1]
    if len(spec) == 3 and spec[2] == "+1":
        year += 1
    return date(year, month, day)


def build_calendar(form_codes: List[str], year: int) -> List[CalendarEntry]:
    """Expand each required form into its statutory filing dates for the year."""
    today = date.today()
    entries: List[CalendarEntry] = []
    for code in form_codes:
        for period_label, spec in DEADLINES.get(code, []):
            due = _resolve_date(year, spec)
            entries.append(
                CalendarEntry(
                    form_code=code,
                    period=f"{period_label} {year}",
                    due_date=due.isoformat(),
                    days_until_due=(due - today).days,
                )
            )
    entries.sort(key=lambda e: e.due_date)
    return entries


# --------------------------------------------------------------------------
# Regime comparison (the number that answers "8% or graduated?")
# --------------------------------------------------------------------------
def compare_regimes(
    gross: float,
    expenses: float,
    is_vat: bool,
    is_mixed_income: bool,
) -> dict:
    """Compute total annual liability under each viable regime and pick the cheaper."""
    net = max(0.0, gross - expenses)

    grad_income = graduated_income_tax(net)
    business_tax = vat_due(gross, expenses) if is_vat else percentage_tax(gross)
    graduated_total = grad_income + business_tax

    # 8% is unavailable once VAT-registered (i.e. above the VAT threshold).
    eight = None if is_vat else eight_percent_tax(gross, is_mixed_income)
    eight_total = eight if eight is not None else float("inf")

    if eight is not None and eight_total <= graduated_total:
        recommended = "8_percent"
        best, alt = eight_total, graduated_total
    else:
        recommended = "graduated"
        best, alt = graduated_total, eight_total

    savings = 0.0 if alt == float("inf") else max(0.0, alt - best)

    return {
        "net_taxable_income": net,
        "graduated_income_tax": grad_income,
        "eight_percent_tax": eight,
        "percentage_tax": None if is_vat else business_tax,
        "vat_due": business_tax if is_vat else None,
        "recommended_regime": recommended,
        "estimated_total_annual_liability": best,
        "savings_vs_alternative": savings,
    }
