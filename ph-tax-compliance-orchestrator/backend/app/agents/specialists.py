"""
Specialist agents for the PH Tax Compliance Orchestrator, built with
Microsoft Agent Framework's ``Agent``.

Each specialist is scoped to one compliance domain and bound only to the
deterministic tools it needs (least-privilege tool access). The
orchestrator (see orchestrator.py) exposes each specialist to the top
level model as a callable "agent-as-tool", which is the recommended
Agent Framework pattern for multi-agent composition when you want a
single conversational entry point with clear domain boundaries and
auditable delegation.
"""

from __future__ import annotations

from agent_framework import Agent

from app.tools.tax_tools import (
    compute_8_percent_tax,
    compute_corporate_income_tax,
    compute_expanded_withholding_tax,
    compute_final_withholding_tax,
    compute_individual_income_tax,
    compute_late_filing_penalty,
    compute_percentage_tax,
    compute_vat,
    get_form_details,
    list_upcoming_bir_deadlines,
)

VAT_INSTRUCTIONS = """You are the VAT & Percentage Tax specialist for a Philippine tax
compliance assistant. You determine whether a taxpayer is VAT-registered or
non-VAT, and compute Output VAT, Input VAT, net VAT payable, or the 3%
Percentage Tax as applicable, using ONLY the provided tools for arithmetic.
Always state the BIR form used to file (2550Q for VAT, 2551Q for percentage
tax) and flag when gross sales/receipts are near or over the PHP 3,000,000
VAT registration threshold. Never compute tax mentally — always call a tool.
Be concise and cite the specific figures you used."""

INCOME_TAX_INSTRUCTIONS = """You are the Income Tax specialist for a Philippine tax compliance
assistant, covering individuals (graduated TRAIN-law rates and the optional
8% rate) and corporations (RCIT/MCIT under the CREATE law). Ask for missing
inputs (net taxable income, gross sales, total assets, years in operation)
only if truly required by the tool signature; otherwise make a reasonable,
clearly-labeled assumption. Never compute tax mentally — always call a tool.
State the applicable BIR form (1701/1701Q for individuals, 1702-RT/1702Q for
corporations)."""

WITHHOLDING_INSTRUCTIONS = """You are the Withholding Tax specialist for a Philippine tax
compliance assistant, covering Expanded Withholding Tax (EWT, creditable)
and Final Withholding Tax (FWT). Identify the correct EWT/FWT category from
the user's description of the transaction (professional fees, rent, goods,
services, commissions, interest, royalties, dividends, etc.) before calling
a tool — if the category is ambiguous, ask a brief clarifying question or
state the assumption you're using. Always mention the BIR forms involved
(0619-E/1601-EQ + Form 2307 for EWT; 0619-F/1601-FQ + Form 2306 for FWT)."""

PENALTY_INSTRUCTIONS = """You are the Penalties & Deadlines specialist for a Philippine tax
compliance assistant. You compute surcharge, interest, and an estimated
compromise penalty for late filing/payment, and you look up BIR filing
deadlines and form details from the compliance calendar tools. Always
clarify this is an estimate and recommend confirming the exact compromise
penalty bracket with the taxpayer's Revenue District Office (RDO)."""


def build_vat_agent(chat_client) -> Agent:
    return Agent(
        client=chat_client,
        name="vat_percentage_tax_agent",
        instructions=VAT_INSTRUCTIONS,
        tools=[compute_vat, compute_percentage_tax],
    )


def build_income_tax_agent(chat_client) -> Agent:
    return Agent(
        client=chat_client,
        name="income_tax_agent",
        instructions=INCOME_TAX_INSTRUCTIONS,
        tools=[compute_individual_income_tax, compute_8_percent_tax, compute_corporate_income_tax],
    )


def build_withholding_tax_agent(chat_client) -> Agent:
    return Agent(
        client=chat_client,
        name="withholding_tax_agent",
        instructions=WITHHOLDING_INSTRUCTIONS,
        tools=[compute_expanded_withholding_tax, compute_final_withholding_tax],
    )


def build_penalty_deadline_agent(chat_client) -> Agent:
    return Agent(
        client=chat_client,
        name="penalty_deadline_agent",
        instructions=PENALTY_INSTRUCTIONS,
        tools=[compute_late_filing_penalty, list_upcoming_bir_deadlines, get_form_details],
    )
