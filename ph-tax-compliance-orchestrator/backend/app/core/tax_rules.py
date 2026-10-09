"""
Philippine tax reference data (BIR / NIRC as amended by the TRAIN Law,
CREATE Law and CREATE MORE Law, current as of the ``bir_ruleset_year``
setting).

IMPORTANT: This module encodes tax rules in a structured, auditable way
so the agents reason over *data*, not memorized numbers. It is provided
for educational / workflow-automation purposes only and is NOT a
substitute for advice from a Philippine CPA, tax lawyer, or the BIR
itself. Rates, thresholds and deadlines change with new Revenue
Regulations / Revenue Memorandum Circulars — always confirm against the
latest official BIR issuance before filing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# VAT
# ---------------------------------------------------------------------------
VAT_RATE = 0.12
VAT_REGISTRATION_THRESHOLD_PHP = 3_000_000.00  # annual gross sales/receipts

# ---------------------------------------------------------------------------
# Percentage Tax (for non-VAT registered taxpayers, Sec. 116 NIRC)
# ---------------------------------------------------------------------------
PERCENTAGE_TAX_RATE = 0.03

# ---------------------------------------------------------------------------
# Individual Income Tax — TRAIN Law graduated table (effective 2023 onward)
# Each bracket: (lower_bound_exclusive, upper_bound_inclusive, base_tax, rate_on_excess)
# ---------------------------------------------------------------------------
INDIVIDUAL_INCOME_TAX_BRACKETS = [
    {"floor": 0, "ceiling": 250_000, "base_tax": 0.0, "rate": 0.00},
    {"floor": 250_000, "ceiling": 400_000, "base_tax": 0.0, "rate": 0.15},
    {"floor": 400_000, "ceiling": 800_000, "base_tax": 22_500.0, "rate": 0.20},
    {"floor": 800_000, "ceiling": 2_000_000, "base_tax": 102_500.0, "rate": 0.25},
    {"floor": 2_000_000, "ceiling": 8_000_000, "base_tax": 402_500.0, "rate": 0.30},
    {"floor": 8_000_000, "ceiling": None, "base_tax": 2_202_500.0, "rate": 0.35},
]

# ---------------------------------------------------------------------------
# Regular Corporate Income Tax (CREATE Law)
# ---------------------------------------------------------------------------
RCIT_RATE_REGULAR = 0.25
RCIT_RATE_MSME = 0.20  # net taxable income <= 5M AND total assets <= 100M (excl. land)
MSME_TAXABLE_INCOME_CAP = 5_000_000.00
MSME_TOTAL_ASSET_CAP = 100_000_000.00
MCIT_RATE = 0.02  # Minimum Corporate Income Tax, applicable from 4th year of operations

# ---------------------------------------------------------------------------
# Expanded Withholding Tax (EWT) — common items, Revenue Regulations 2-98 as amended
# ---------------------------------------------------------------------------
EWT_RATES = {
    "professional_fees_individual": 0.05,       # <=3M gross income for the year
    "professional_fees_individual_high": 0.10,  # >3M gross income for the year
    "professional_fees_corporate": 0.10,
    "professional_fees_corporate_high": 0.15,
    "rentals_real_property": 0.05,
    "rentals_personal_property": 0.05,
    "goods_purchases": 0.01,
    "services_purchases": 0.02,
    "commissions": 0.10,
    "director_fees_non_employee": 0.10,
    "income_payments_to_contractors": 0.02,
    "income_from_top_withholding_agents_goods": 0.01,
    "income_from_top_withholding_agents_services": 0.02,
}

WITHHOLDING_TAX_ON_COMPENSATION_NOTE = (
    "Withholding Tax on Compensation follows the BIR withholding tax "
    "table for compensation (aligned with the graduated income tax "
    "brackets) and depends on pay period, taxable allowances, and "
    "statutory deduction exemptions. Use compute_income_tax on the "
    "annualized taxable compensation as an approximation; for payroll-grade "
    "accuracy, integrate the official BIR withholding tax tables per pay period."
)

# Final Withholding Tax (FWT) common rates
FWT_RATES = {
    "interest_bank_deposit": 0.20,
    "royalties": 0.20,
    "dividends_individual_citizen_resident": 0.10,
    "dividends_nonresident_alien_etb": 0.20,
    "prizes_over_10000": 0.20,
}

# ---------------------------------------------------------------------------
# Penalties (Sec. 248-249 NIRC)
# ---------------------------------------------------------------------------
SURCHARGE_RATE_ORDINARY = 0.25       # late filing/payment, no fraud
SURCHARGE_RATE_WILLFUL_NEGLECT = 0.50
ANNUAL_INTEREST_RATE = 0.12          # per annum, on unpaid amount, computed daily
COMPROMISE_PENALTY_MIN = 200.0
COMPROMISE_PENALTY_MAX = 50_000.0


@dataclass(frozen=True)
class BirForm:
    code: str
    title: str
    frequency: str  # monthly | quarterly | annual
    day_of_month_deadline: int
    months_offset: int = 0  # months after period end when the deadline falls
    notes: str = ""


# ---------------------------------------------------------------------------
# BIR compliance calendar — core recurring forms most SMEs/professionals deal with.
# Deadlines are expressed relative to the *end of the covered period*.
# ---------------------------------------------------------------------------
BIR_FORMS: list[BirForm] = [
    BirForm("0619-E", "Monthly Remittance of Creditable Income Tax Withheld (EWT)",
            "monthly", 10, 1, "Due on/before the 10th day of the following month (eFPS: staggered by industry)."),
    BirForm("0619-F", "Monthly Remittance of Final Income Taxes Withheld",
            "monthly", 10, 1, "Due on/before the 10th day of the following month."),
    BirForm("1601-EQ", "Quarterly Remittance Return of Creditable Income Taxes Withheld (EWT)",
            "quarterly", 30, 1, "Due on/before the last day of the month following the close of the quarter."),
    BirForm("1601-FQ", "Quarterly Remittance Return of Final Income Taxes Withheld",
            "quarterly", 30, 1, "Due on/before the last day of the month following the close of the quarter."),
    BirForm("2550Q", "Quarterly Value-Added Tax Return",
            "quarterly", 25, 1, "Due within 25 days after the close of each taxable quarter."),
    BirForm("2551Q", "Quarterly Percentage Tax Return",
            "quarterly", 25, 1, "Due within 25 days after the close of each taxable quarter."),
    BirForm("1701Q", "Quarterly Income Tax Return for Individuals (self-employed/professionals)",
            "quarterly", 15, 2, "Due on/before May 15, Aug 15, Nov 15 for Q1-Q3; annual return covers Q4."),
    BirForm("1702Q", "Quarterly Income Tax Return for Corporations",
            "quarterly", 60, 0, "Due within 60 days from the close of each quarter."),
    BirForm("1701", "Annual Income Tax Return (Individuals)",
            "annual", 15, 4, "Due on/before April 15 of the following year."),
    BirForm("1702-RT", "Annual Income Tax Return (Corporations, regular rate)",
            "annual", 15, 4, "Due on/before the 15th day of the 4th month following the close of the fiscal year."),
    BirForm("1604-C", "Annual Information Return of Income Tax Withheld on Compensation",
            "annual", 31, 1, "Due on/before Jan 31 of the following year."),
    BirForm("1604-E", "Annual Information Return of Creditable Income Taxes Withheld (EWT)",
            "annual", 1, 3, "Due on/before March 1 of the following year."),
    BirForm("1604-F", "Annual Information Return of Final Income Taxes Withheld",
            "annual", 31, 1, "Due on/before Jan 31 of the following year."),
    BirForm("2316", "Certificate of Compensation Payment/Tax Withheld",
            "annual", 31, 1, "Issued to employees on/before Jan 31 of the following year."),
]

DEFAULT_BOOKS_OF_ACCOUNT_NOTE = (
    "Registered books of account (manual, loose-leaf, or CAS) must be "
    "kept at the place of business and preserved for 10 years per Sec. 235 NIRC "
    "(5 years hard copy + electronic thereafter)."
)
