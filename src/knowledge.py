"""Static Philippine tax knowledge base.

Kept as plain data so it can be reviewed by a CPA and updated the moment the BIR
issues a new Revenue Regulation. The agents *reason about* this data; they never
invent rates or deadlines.

NOTE: Figures reflect a TRAIN-law baseline and are illustrative. Verify against
the latest BIR issuances (and the Ease of Paying Taxes Act, RA 11976) before
relying on them.
"""

from __future__ import annotations

from typing import Dict, List

# --- Graduated income-tax brackets (annual, individuals) ------------------
# Each bracket: income above `floor` is taxed at `base` + `rate` * (income - floor).
GRADUATED_BRACKETS: List[Dict[str, float]] = [
    {"floor": 0,          "base": 0,          "rate": 0.00},
    {"floor": 250_000,    "base": 0,          "rate": 0.15},
    {"floor": 400_000,    "base": 22_500,     "rate": 0.20},
    {"floor": 800_000,    "base": 102_500,    "rate": 0.25},
    {"floor": 2_000_000,  "base": 402_500,    "rate": 0.30},
    {"floor": 8_000_000,  "base": 2_202_500,  "rate": 0.35},
]

# --- Form registry --------------------------------------------------------
FORMS: Dict[str, Dict[str, str]] = {
    "1701A": {
        "name": "Annual Income Tax Return (purely business/profession)",
        "frequency": "annual",
        "purpose": "Annual income tax for individuals using the 8% rate or Optional Standard Deduction.",
    },
    "1701": {
        "name": "Annual Income Tax Return (mixed income / itemized)",
        "frequency": "annual",
        "purpose": "Annual income tax for mixed-income earners or those using itemized deductions.",
    },
    "1701Q": {
        "name": "Quarterly Income Tax Return",
        "frequency": "quarterly",
        "purpose": "Declares income tax for the first three quarters of the year.",
    },
    "2551Q": {
        "name": "Quarterly Percentage Tax Return",
        "frequency": "quarterly",
        "purpose": "Business tax for non-VAT taxpayers (3% of gross quarterly receipts).",
    },
    "2550Q": {
        "name": "Quarterly Value-Added Tax Return",
        "frequency": "quarterly",
        "purpose": "VAT return for VAT-registered taxpayers (12% net of input VAT).",
    },
}

# --- Statutory due dates --------------------------------------------------
# (month, day) tuples; a trailing "+1" flags that the deadline falls in the
# following calendar year.
DEADLINES: Dict[str, List] = {
    "1701Q": [("Q1", (5, 15)), ("Q2", (8, 15)), ("Q3", (11, 15))],
    "1701A": [("Annual", (4, 15, "+1"))],
    "1701":  [("Annual", (4, 15, "+1"))],
    "2551Q": [("Q1", (4, 25)), ("Q2", (7, 25)), ("Q3", (10, 25)), ("Q4", (1, 25, "+1"))],
    "2550Q": [("Q1", (4, 25)), ("Q2", (7, 25)), ("Q3", (10, 25)), ("Q4", (1, 25, "+1"))],
}
