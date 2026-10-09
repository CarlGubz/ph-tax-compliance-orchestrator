"""Pydantic request/response schemas for the REST API."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Client-generated conversation/session id.")
    message: str = Field(..., min_length=1, description="The user's message.")


class ChatResponse(BaseModel):
    session_id: str
    reply: str


class VatRequest(BaseModel):
    gross_sales_or_receipts: float
    input_vat: float = 0.0
    vat_inclusive: bool = False


class PercentageTaxRequest(BaseModel):
    gross_sales_or_receipts: float


class IndividualIncomeTaxRequest(BaseModel):
    annual_taxable_income: float


class EightPercentTaxRequest(BaseModel):
    gross_sales_or_receipts: float
    non_operating_income: float = 0.0


class CorporateIncomeTaxRequest(BaseModel):
    net_taxable_income: float
    total_assets_excl_land: float
    gross_income: float
    years_in_operation: int


class EwtRequest(BaseModel):
    income_payment: float
    category: str


class FwtRequest(BaseModel):
    income_payment: float
    category: str


class PenaltyRequest(BaseModel):
    basic_tax_due: float
    days_late: int
    willful_neglect: bool = False


class DeadlinesQuery(BaseModel):
    as_of_date: Optional[str] = None
    horizon_days: int = 60
