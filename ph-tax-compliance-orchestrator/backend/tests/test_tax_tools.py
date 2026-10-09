"""
Unit tests for the deterministic tax tools. These do NOT require any LLM
or network access — they validate the pure-python compliance math that
the agents call as tools.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.tools import tax_tools  # noqa: E402


def test_compute_vat_exclusive():
    result = tax_tools.compute_vat(gross_sales_or_receipts=100_000, input_vat=2_000)
    assert result["output_vat"] == 12_000.0
    assert result["net_vat_payable"] == 10_000.0


def test_compute_vat_inclusive():
    result = tax_tools.compute_vat(gross_sales_or_receipts=112_000, input_vat=0, vat_inclusive=True)
    assert round(result["vatable_sales"], 2) == 100_000.0
    assert round(result["output_vat"], 2) == 12_000.0


def test_compute_percentage_tax():
    result = tax_tools.compute_percentage_tax(500_000)
    assert result["percentage_tax_due"] == 15_000.0


def test_individual_income_tax_zero_bracket():
    result = tax_tools.compute_individual_income_tax(200_000)
    assert result["annual_income_tax_due"] == 0.0


def test_individual_income_tax_middle_bracket():
    # 500,000 taxable income -> bracket 400,000-800,000: 22,500 + 20% of (500,000-400,000)
    result = tax_tools.compute_individual_income_tax(500_000)
    assert result["annual_income_tax_due"] == 42_500.0


def test_individual_income_tax_top_bracket():
    result = tax_tools.compute_individual_income_tax(10_000_000)
    # 2,202,500 + 35% of (10,000,000 - 8,000,000) = 2,202,500 + 700,000
    assert result["annual_income_tax_due"] == 2_902_500.0


def test_eight_percent_tax():
    result = tax_tools.compute_8_percent_tax(gross_sales_or_receipts=1_000_000)
    # (1,000,000 - 250,000) * 8% = 60,000
    assert result["tax_due_at_8_percent"] == 60_000.0


def test_corporate_income_tax_msme_rate():
    result = tax_tools.compute_corporate_income_tax(
        net_taxable_income=1_000_000,
        total_assets_excl_land=10_000_000,
        gross_income=5_000_000,
        years_in_operation=2,
    )
    assert result["is_msme_rate"] is True
    assert result["rcit_amount"] == 200_000.0
    assert result["mcit_applicable"] is False
    assert result["tax_due"] == 200_000.0


def test_corporate_income_tax_mcit_kicks_in():
    result = tax_tools.compute_corporate_income_tax(
        net_taxable_income=100_000,
        total_assets_excl_land=200_000_000,
        gross_income=10_000_000,
        years_in_operation=5,
    )
    assert result["mcit_applicable"] is True
    # RCIT = 100,000 * 25% = 25,000 ; MCIT = 10,000,000 * 2% = 200,000 -> MCIT wins
    assert result["basis_used"] == "MCIT"
    assert result["tax_due"] == 200_000.0


def test_expanded_withholding_tax_known_category():
    result = tax_tools.compute_expanded_withholding_tax(50_000, "services_purchases")
    assert result["ewt_withheld"] == 1_000.0
    assert result["net_amount_payable_to_payee"] == 49_000.0


def test_expanded_withholding_tax_unknown_category():
    result = tax_tools.compute_expanded_withholding_tax(50_000, "not_a_real_category")
    assert "error" in result


def test_final_withholding_tax():
    result = tax_tools.compute_final_withholding_tax(10_000, "interest_bank_deposit")
    assert result["fwt_withheld"] == 2_000.0


def test_late_filing_penalty_ordinary():
    result = tax_tools.compute_late_filing_penalty(basic_tax_due=10_000, days_late=30)
    assert result["surcharge_amount"] == 2_500.0
    assert result["interest_amount"] == round(10_000 * 0.12 * (30 / 365.0), 2)
    assert result["total_amount_due"] > 10_000


def test_late_filing_penalty_willful_neglect_doubles_surcharge():
    ordinary = tax_tools.compute_late_filing_penalty(10_000, 30, willful_neglect=False)
    willful = tax_tools.compute_late_filing_penalty(10_000, 30, willful_neglect=True)
    assert willful["surcharge_amount"] == ordinary["surcharge_amount"] * 2


def test_list_upcoming_bir_deadlines_returns_sorted_results():
    result = tax_tools.list_upcoming_bir_deadlines(as_of_date="2026-01-01", horizon_days=45)
    deadlines = result["deadlines"]
    assert len(deadlines) > 0
    dates = [d["deadline"] for d in deadlines]
    assert dates == sorted(dates)


def test_get_form_details_known_form():
    result = tax_tools.get_form_details("2550Q")
    assert result["form_code"] == "2550Q"


def test_get_form_details_unknown_form():
    result = tax_tools.get_form_details("9999-X")
    assert "error" in result
