"""
REST API routes.

Two tiers are exposed on purpose:

1. ``/api/chat`` — the conversational entry point, backed by the
   Microsoft Agent Framework orchestrator + specialist agents.
2. ``/api/tools/*`` — direct, deterministic access to the same tax
   computation functions the agents use, with no LLM in the loop. This
   is what a real finance/back-office system would call for guaranteed,
   reproducible numbers, and it's also what the frontend's calculator
   forms use for instant, low-latency results.
"""

from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, Query

from app.agents.session_manager import active_session_count, drop_session, get_or_create_thread, get_orchestrator
from app.api.schemas import (
    ChatRequest,
    ChatResponse,
    CorporateIncomeTaxRequest,
    EightPercentTaxRequest,
    EwtRequest,
    FwtRequest,
    IndividualIncomeTaxRequest,
    PenaltyRequest,
    PercentageTaxRequest,
    VatRequest,
)
from app.core.config import get_settings
from app.tools import tax_tools

router = APIRouter()


def _check_api_key(x_api_key: str | None) -> None:
    settings = get_settings()
    if settings.api_auth_key and x_api_key != settings.api_auth_key:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key.")


@router.get("/health")
async def health():
    return {"status": "ok", "active_sessions": active_session_count()}


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, x_api_key: str | None = Header(default=None)):
    _check_api_key(x_api_key)
    orchestrator = get_orchestrator()
    thread = get_or_create_thread(payload.session_id)
    try:
        result = await orchestrator.run(payload.message, session=thread)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Agent execution failed: {exc}") from exc
    return ChatResponse(session_id=payload.session_id, reply=str(result))


@router.delete("/chat/{session_id}")
async def end_session(session_id: str):
    dropped = drop_session(session_id)
    return {"session_id": session_id, "dropped": dropped}


# --- Deterministic tool endpoints (no LLM) --------------------------------

@router.post("/tools/vat")
async def tool_vat(payload: VatRequest):
    return tax_tools.compute_vat(payload.gross_sales_or_receipts, payload.input_vat, payload.vat_inclusive)


@router.post("/tools/percentage-tax")
async def tool_percentage_tax(payload: PercentageTaxRequest):
    return tax_tools.compute_percentage_tax(payload.gross_sales_or_receipts)


@router.post("/tools/individual-income-tax")
async def tool_individual_income_tax(payload: IndividualIncomeTaxRequest):
    return tax_tools.compute_individual_income_tax(payload.annual_taxable_income)


@router.post("/tools/eight-percent-tax")
async def tool_eight_percent_tax(payload: EightPercentTaxRequest):
    return tax_tools.compute_8_percent_tax(payload.gross_sales_or_receipts, payload.non_operating_income)


@router.post("/tools/corporate-income-tax")
async def tool_corporate_income_tax(payload: CorporateIncomeTaxRequest):
    return tax_tools.compute_corporate_income_tax(
        payload.net_taxable_income, payload.total_assets_excl_land,
        payload.gross_income, payload.years_in_operation,
    )


@router.post("/tools/expanded-withholding-tax")
async def tool_ewt(payload: EwtRequest):
    return tax_tools.compute_expanded_withholding_tax(payload.income_payment, payload.category)  # type: ignore[arg-type]


@router.post("/tools/final-withholding-tax")
async def tool_fwt(payload: FwtRequest):
    return tax_tools.compute_final_withholding_tax(payload.income_payment, payload.category)  # type: ignore[arg-type]


@router.post("/tools/late-filing-penalty")
async def tool_penalty(payload: PenaltyRequest):
    return tax_tools.compute_late_filing_penalty(payload.basic_tax_due, payload.days_late, payload.willful_neglect)


@router.get("/tools/deadlines")
async def tool_deadlines(as_of_date: str | None = Query(default=None), horizon_days: int = Query(default=60)):
    return tax_tools.list_upcoming_bir_deadlines(as_of_date, horizon_days)


@router.get("/tools/forms/{form_code}")
async def tool_form_details(form_code: str):
    return tax_tools.get_form_details(form_code)


@router.get("/tools/ewt-categories")
async def tool_ewt_categories():
    from app.core.tax_rules import EWT_RATES
    return EWT_RATES


@router.get("/tools/fwt-categories")
async def tool_fwt_categories():
    from app.core.tax_rules import FWT_RATES
    return FWT_RATES
