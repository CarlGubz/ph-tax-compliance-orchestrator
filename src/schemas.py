"""Typed contracts passed between agents.

Using Pydantic models as the interface between nodes gives us three things:
validation, self-documenting state, and reliable LLM structured output via
``llm.with_structured_output(Model)``.
"""

from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class TaxpayerProfile(BaseModel):
    """Normalised picture of the taxpayer, extracted from free-text intake."""

    registration_type: Literal[
        "self_employed", "professional", "mixed_income",
        "sole_proprietor", "unknown",
    ] = Field(description="How the taxpayer is registered with the BIR.")
    business_activity: str = Field(description="Nature of trade, service, or profession.")
    income_sources: List[str] = Field(
        default_factory=list,
        description="e.g. ['freelance design', 'employment', 'online store'].",
    )
    estimated_gross_annual: Optional[float] = Field(
        default=None, description="Estimated annual gross sales/receipts in PHP."
    )
    estimated_deductible_expenses: Optional[float] = Field(
        default=None, description="Estimated annual deductible business expenses in PHP."
    )
    is_vat_registered: Optional[bool] = Field(
        default=None, description="True if currently VAT-registered."
    )
    has_employees: bool = Field(default=False)
    rdo_code: Optional[str] = Field(default=None, description="Revenue District Office code, if known.")
    confidence: float = Field(
        default=0.0, ge=0.0, le=1.0,
        description="Extractor confidence that the profile is complete and correct.",
    )
    missing_fields: List[str] = Field(
        default_factory=list,
        description="Critical fields that are still unknown and block a safe recommendation.",
    )
    notes: str = Field(default="")


class RegimeDecision(BaseModel):
    """The recommended income-tax and business-tax treatment."""

    income_tax_regime: Literal["8_percent", "graduated"]
    business_tax: Literal["vat", "percentage_tax", "none"]
    eligible_income_tax_options: List[str] = Field(default_factory=list)
    rationale: str = Field(description="Plain-language reason for the recommendation.")
    warnings: List[str] = Field(default_factory=list)


class FormRequirement(BaseModel):
    form_code: str
    form_name: str
    frequency: Literal["annual", "quarterly", "monthly"]
    purpose: str


class CalendarEntry(BaseModel):
    form_code: str
    period: str          # e.g. "Q1 2026" or "Annual 2025"
    due_date: str        # ISO date string
    days_until_due: int


class TaxComputation(BaseModel):
    net_taxable_income: float
    graduated_income_tax: float
    eight_percent_tax: Optional[float]
    percentage_tax: Optional[float]
    vat_due: Optional[float]
    recommended_regime: Literal["8_percent", "graduated"]
    estimated_total_annual_liability: float
    savings_vs_alternative: float = Field(
        description="How much the recommended regime saves against the other option (PHP)."
    )
    assumptions: List[str] = Field(default_factory=list)
