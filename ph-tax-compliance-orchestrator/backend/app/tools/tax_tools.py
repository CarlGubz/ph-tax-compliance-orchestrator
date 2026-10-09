"""
Deterministic Philippine tax computation & compliance-calendar tools.

These are plain, type-annotated, well-documented Python functions with
NO hidden LLM calls. Microsoft Agent Framework agents bind to these
functions as "tools" (function calling) — the LLM decides *when* to
call them and how to present the result, but the arithmetic itself is
100% deterministic and independently unit-testable. This separation is
the whole point of an "orchestrator" for a compliance domain: the model
must never be the one doing the math.

Every function returns a plain dict so it serializes cleanly both as a
tool-call result for the agent and as JSON for the REST API.
"""

from __future__ import annotations

import calendar
import datetime as dt
from typing import Literal, Optional

from app.core.tax_rules import (
    ANNUAL_INTEREST_RATE,
    BIR_FORMS,
    COMPROMISE_PENALTY_MAX,
    COMPROMISE_PENALTY_MIN,
    EWT_RATES,
    FWT_RATES,
    INDIVIDUAL_INCOME_TAX_BRACKETS,
    MCIT_RATE,
    MSME_TAXABLE_INCOME_CAP,
    MSME_TOTAL_ASSET_CAP,
    PERCENTAGE_TAX_RATE,
    RCIT_RATE_MSME,
    RCIT_RATE_REGULAR,
    SURCHARGE_RATE_ORDINARY,
    SURCHARGE_RATE_WILLFUL_NEGLECT,
    VAT_RATE,
    VAT_REGISTRATION_THRESHOLD_PHP,
)


def _round2(x: float) -> float:
    return round(x + 1e-9, 2)


# ---------------------------------------------------------------------------
# VAT
# ---------------------------------------------------------------------------
def compute_vat(gross_sales_or_receipts: float, input_vat: float = 0.0,
                 vat_inclusive: bool = False) -> dict:
    """Compute output VAT, net VAT payable, and registration guidance.

    Args:
        gross_sales_or_receipts: Total sales/receipts for the period.
        input_vat: Creditable input VAT for the same period (from purchases).
        vat_inclusive: True if gross_sales_or_receipts already includes VAT.

    Returns:
        dict with vatable_sales, output_vat, input_vat, net_vat_payable,
        and a registration_note if the taxpayer is near/over the VAT threshold.
    """
    if vat_inclusive:
        vatable_sales = gross_sales_or_receipts / (1 + VAT_RATE)
    else:
        vatable_sales = gross_sales_or_receipts

    output_vat = vatable_sales * VAT_RATE
    net_vat_payable = output_vat - input_vat

    return {
        "vat_rate": VAT_RATE,
        "vatable_sales": _round2(vatable_sales),
        "output_vat": _round2(output_vat),
        "input_vat": _round2(input_vat),
        "net_vat_payable": _round2(net_vat_payable),
        "vat_registration_threshold_php": VAT_REGISTRATION_THRESHOLD_PHP,
        "registration_note": (
            "Annual gross sales/receipts exceeding PHP 3,000,000 require mandatory "
            "VAT registration (BIR Form 1905/1901/1903 update) — percentage tax no "
            "longer applies once this threshold is breached."
        ),
    }


# ---------------------------------------------------------------------------
# Percentage Tax
# ---------------------------------------------------------------------------
def compute_percentage_tax(gross_sales_or_receipts: float) -> dict:
    """Compute the 3% Percentage Tax (Sec. 116 NIRC) for non-VAT taxpayers.

    Args:
        gross_sales_or_receipts: Total quarterly sales/receipts.
    """
    tax = gross_sales_or_receipts * PERCENTAGE_TAX_RATE
    return {
        "percentage_tax_rate": PERCENTAGE_TAX_RATE,
        "gross_sales_or_receipts": _round2(gross_sales_or_receipts),
        "percentage_tax_due": _round2(tax),
        "applicability_note": (
            "Applies to self-employed individuals/entities NOT VAT-registered with "
            "annual gross sales/receipts <= PHP 3,000,000. Filed quarterly via BIR Form 2551Q."
        ),
    }


# ---------------------------------------------------------------------------
# Individual Income Tax (graduated, TRAIN law)
# ---------------------------------------------------------------------------
def compute_individual_income_tax(annual_taxable_income: float) -> dict:
    """Compute annual individual income tax under the TRAIN law graduated table.

    Args:
        annual_taxable_income: Net taxable income for the year (after allowed
            deductions/exemptions — e.g. the flat PHP 250,000 deduction for
            8% preferential-rate filers is NOT applied here; that path is
            handled by compute_8_percent_tax).
    """
    income = max(0.0, annual_taxable_income)
    bracket_used = None
    for bracket in INDIVIDUAL_INCOME_TAX_BRACKETS:
        ceiling = bracket["ceiling"]
        if ceiling is None or income <= ceiling:
            bracket_used = bracket
            break
    tax = bracket_used["base_tax"] + (income - bracket_used["floor"]) * bracket_used["rate"]
    return {
        "annual_taxable_income": _round2(income),
        "bracket": {
            "floor": bracket_used["floor"],
            "ceiling": bracket_used["ceiling"],
            "rate_on_excess": bracket_used["rate"],
        },
        "annual_income_tax_due": _round2(max(0.0, tax)),
        "law_reference": "NIRC Sec. 24(A), as amended by RA 10963 (TRAIN Law)",
    }


def compute_8_percent_tax(gross_sales_or_receipts: float, non_operating_income: float = 0.0) -> dict:
    """Compute tax under the optional 8% flat rate for self-employed/professionals
    whose gross sales/receipts do not exceed the VAT threshold (in lieu of the
    graduated income tax AND percentage tax).

    Args:
        gross_sales_or_receipts: Annual gross sales/receipts.
        non_operating_income: Other non-operating income for the year.
    """
    total = gross_sales_or_receipts + non_operating_income
    exempt_deduction = 250_000.0
    taxable = max(0.0, total - exempt_deduction)
    tax = taxable * 0.08
    return {
        "gross_sales_or_receipts": _round2(gross_sales_or_receipts),
        "non_operating_income": _round2(non_operating_income),
        "less_250000_exemption": exempt_deduction,
        "taxable_base": _round2(taxable),
        "tax_due_at_8_percent": _round2(tax),
        "eligibility_note": (
            "Available only if annual gross sales/receipts and other non-operating "
            "income do NOT exceed the PHP 3,000,000 VAT threshold, elected at the "
            "start of the taxable year (1st quarter return / registration update) "
            "and irrevocable for the year."
        ),
    }


# ---------------------------------------------------------------------------
# Corporate Income Tax (CREATE law)
# ---------------------------------------------------------------------------
def compute_corporate_income_tax(net_taxable_income: float, total_assets_excl_land: float,
                                  gross_income: float, years_in_operation: int) -> dict:
    """Compute Regular Corporate Income Tax (RCIT) vs Minimum Corporate Income Tax (MCIT)
    and return the higher of the two, per CREATE law rules.

    Args:
        net_taxable_income: Net taxable income for the year.
        total_assets_excl_land: Total assets excluding land where the office/plant sits.
        gross_income: Gross income for the year (basis of MCIT).
        years_in_operation: Number of years since BIR registration (MCIT starts on the 4th year).
    """
    is_msme = net_taxable_income <= MSME_TAXABLE_INCOME_CAP and total_assets_excl_land <= MSME_TOTAL_ASSET_CAP
    rcit_rate = RCIT_RATE_MSME if is_msme else RCIT_RATE_REGULAR
    rcit = max(0.0, net_taxable_income) * rcit_rate

    mcit_applicable = years_in_operation >= 4
    mcit = gross_income * MCIT_RATE if mcit_applicable else 0.0

    tax_due = max(rcit, mcit) if mcit_applicable else rcit
    basis = "MCIT" if (mcit_applicable and mcit > rcit) else "RCIT"

    return {
        "is_msme_rate": is_msme,
        "rcit_rate_applied": rcit_rate,
        "rcit_amount": _round2(rcit),
        "mcit_applicable": mcit_applicable,
        "mcit_amount": _round2(mcit),
        "tax_due": _round2(tax_due),
        "basis_used": basis,
        "law_reference": "NIRC as amended by RA 11534 (CREATE Law)",
    }


# ---------------------------------------------------------------------------
# Withholding Tax
# ---------------------------------------------------------------------------
EWTCategory = Literal[
    "professional_fees_individual", "professional_fees_individual_high",
    "professional_fees_corporate", "professional_fees_corporate_high",
    "rentals_real_property", "rentals_personal_property", "goods_purchases",
    "services_purchases", "commissions", "director_fees_non_employee",
    "income_payments_to_contractors", "income_from_top_withholding_agents_goods",
    "income_from_top_withholding_agents_services",
]


def compute_expanded_withholding_tax(income_payment: float, category: EWTCategory) -> dict:
    """Compute Expanded Withholding Tax (EWT) to be withheld by the payor.

    Args:
        income_payment: Gross amount of the income payment (before withholding).
        category: One of the recognized EWT categories (see EWT_RATES keys).
    """
    rate = EWT_RATES.get(category)
    if rate is None:
        return {"error": f"Unknown EWT category '{category}'. Valid: {list(EWT_RATES.keys())}"}
    withheld = income_payment * rate
    net_payment = income_payment - withheld
    return {
        "category": category,
        "ewt_rate": rate,
        "gross_income_payment": _round2(income_payment),
        "ewt_withheld": _round2(withheld),
        "net_amount_payable_to_payee": _round2(net_payment),
        "filing_note": "Remit via BIR Form 0619-E monthly and consolidate quarterly via 1601-EQ; issue Form 2307 to the payee.",
    }


FWTCategory = Literal[
    "interest_bank_deposit", "royalties", "dividends_individual_citizen_resident",
    "dividends_nonresident_alien_etb", "prizes_over_10000",
]


def compute_final_withholding_tax(income_payment: float, category: FWTCategory) -> dict:
    """Compute Final Withholding Tax (FWT) — a full and final settlement of tax
    on the income item; the payee does not need to report it again.

    Args:
        income_payment: Gross amount subject to final withholding tax.
        category: One of the recognized FWT categories (see FWT_RATES keys).
    """
    rate = FWT_RATES.get(category)
    if rate is None:
        return {"error": f"Unknown FWT category '{category}'. Valid: {list(FWT_RATES.keys())}"}
    withheld = income_payment * rate
    return {
        "category": category,
        "fwt_rate": rate,
        "gross_income_payment": _round2(income_payment),
        "fwt_withheld": _round2(withheld),
        "filing_note": "Remit via BIR Form 0619-F monthly and consolidate quarterly via 1601-FQ; issue Form 2306.",
    }


# ---------------------------------------------------------------------------
# Penalties
# ---------------------------------------------------------------------------
def compute_late_filing_penalty(basic_tax_due: float, days_late: int,
                                 willful_neglect: bool = False) -> dict:
    """Compute total penalty (surcharge + annual interest + compromise) for
    late filing/payment of an internal revenue tax, per Sec. 248-249 NIRC.

    Args:
        basic_tax_due: The basic tax due that was filed/paid late.
        days_late: Number of calendar days between the deadline and actual filing/payment.
        willful_neglect: True if the surcharge should be 50% (willful neglect / fraud)
            instead of the ordinary 25%.
    """
    surcharge_rate = SURCHARGE_RATE_WILLFUL_NEGLECT if willful_neglect else SURCHARGE_RATE_ORDINARY
    surcharge = basic_tax_due * surcharge_rate
    interest = basic_tax_due * ANNUAL_INTEREST_RATE * (max(0, days_late) / 365.0)

    # Simplified compromise penalty scale (actual scale is bracketed per RMO; this
    # approximates using the min/max band scaled lightly by the basic tax amount).
    if basic_tax_due <= 0:
        compromise = 0.0
    else:
        compromise = min(
            COMPROMISE_PENALTY_MAX,
            max(COMPROMISE_PENALTY_MIN, basic_tax_due * 0.01),
        )

    total_penalty = surcharge + interest + compromise
    total_amount_due = basic_tax_due + total_penalty

    return {
        "basic_tax_due": _round2(basic_tax_due),
        "days_late": days_late,
        "surcharge_rate": surcharge_rate,
        "surcharge_amount": _round2(surcharge),
        "annual_interest_rate": ANNUAL_INTEREST_RATE,
        "interest_amount": _round2(interest),
        "compromise_penalty_estimate": _round2(compromise),
        "total_penalty": _round2(total_penalty),
        "total_amount_due": _round2(total_amount_due),
        "disclaimer": (
            "Compromise penalty is a simplified estimate. The BIR compromise "
            "penalty schedule is bracketed by tax type and amount (RMO 7-2015 as "
            "amended) — confirm the exact bracket with your RDO or an accredited tax agent."
        ),
    }


# ---------------------------------------------------------------------------
# Compliance calendar
# ---------------------------------------------------------------------------
def _shift_month(year: int, month: int, offset: int) -> tuple[int, int]:
    total = (year * 12 + (month - 1)) + offset
    return total // 12, (total % 12) + 1


def _safe_day(year: int, month: int, day: int) -> int:
    last_day = calendar.monthrange(year, month)[1]
    return min(day, last_day)


def list_upcoming_bir_deadlines(as_of_date: Optional[str] = None, horizon_days: int = 60) -> dict:
    """List upcoming BIR filing deadlines within a horizon, across the core
    recurring forms most SMEs / self-employed professionals must file.

    Args:
        as_of_date: ISO date (YYYY-MM-DD) to compute "upcoming" from. Defaults to today.
        horizon_days: How many days ahead to look.
    """
    today = dt.date.fromisoformat(as_of_date) if as_of_date else dt.date.today()
    horizon = today + dt.timedelta(days=horizon_days)
    results = []

    for form in BIR_FORMS:
        # Generate candidate period-end dates depending on frequency, then the
        # resulting deadline, scanning a window around "today" for simplicity.
        for year in (today.year - 1, today.year, today.year + 1):
            period_ends = []
            if form.frequency == "monthly":
                period_ends = [dt.date(year, m, calendar.monthrange(year, m)[1]) for m in range(1, 13)]
            elif form.frequency == "quarterly":
                period_ends = [dt.date(year, m, calendar.monthrange(year, m)[1]) for m in (3, 6, 9, 12)]
            elif form.frequency == "annual":
                period_ends = [dt.date(year, 12, 31)]

            for period_end in period_ends:
                dyear, dmonth = _shift_month(period_end.year, period_end.month, form.months_offset)
                dday = _safe_day(dyear, dmonth, form.day_of_month_deadline)
                deadline = dt.date(dyear, dmonth, dday)
                if today <= deadline <= horizon:
                    results.append({
                        "form_code": form.code,
                        "title": form.title,
                        "frequency": form.frequency,
                        "period_covered_end": period_end.isoformat(),
                        "deadline": deadline.isoformat(),
                        "days_remaining": (deadline - today).days,
                        "notes": form.notes,
                    })

    results.sort(key=lambda r: r["deadline"])
    return {"as_of_date": today.isoformat(), "horizon_days": horizon_days, "deadlines": results}


def get_form_details(form_code: str) -> dict:
    """Look up a BIR form's filing frequency, deadline rule, and notes by code.

    Args:
        form_code: e.g. "2550Q", "1701Q", "1604-C".
    """
    for form in BIR_FORMS:
        if form.code.lower() == form_code.lower():
            return {
                "form_code": form.code,
                "title": form.title,
                "frequency": form.frequency,
                "deadline_rule": (
                    f"Day {form.day_of_month_deadline} of the month, "
                    f"{form.months_offset} month(s) after period end."
                ),
                "notes": form.notes,
            }
    return {"error": f"Form '{form_code}' not found in the reference calendar."}


ALL_TOOLS = [
    compute_vat,
    compute_percentage_tax,
    compute_individual_income_tax,
    compute_8_percent_tax,
    compute_corporate_income_tax,
    compute_expanded_withholding_tax,
    compute_final_withholding_tax,
    compute_late_filing_penalty,
    list_upcoming_bir_deadlines,
    get_form_details,
]
