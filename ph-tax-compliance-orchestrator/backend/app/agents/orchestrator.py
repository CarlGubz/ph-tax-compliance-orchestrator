"""
Top-level orchestrator agent for the PH Tax Compliance Orchestrator.

Built with Microsoft Agent Framework. The orchestrator itself never
computes tax — it routes the user's request to the right domain
specialist (agent-as-tool pattern) and synthesizes a single, coherent
answer. This mirrors how a real compliance team works: a general
practitioner who knows *who* to route a question to, backed by
subject-matter specialists who each own one part of the Tax Code.

Each specialist Agent is wrapped as an async tool function with a
clear name/docstring, which Agent Framework surfaces to the orchestrator
model as a callable function (function calling / tool use). This keeps
delegation observable and testable: every hop is a normal tool call that
shows up in the run's tool-call trace.
"""

from __future__ import annotations

from typing import Optional

from agent_framework import Agent

from app.agents.chat_client import build_chat_client
from app.agents.specialists import (
    build_income_tax_agent,
    build_penalty_deadline_agent,
    build_vat_agent,
    build_withholding_tax_agent,
)
from app.core.config import Settings, get_settings

ORCHESTRATOR_INSTRUCTIONS = """You are the PH Tax Compliance Orchestrator, a senior compliance
lead assisting Philippine small/medium businesses, freelancers, and
professionals with BIR tax questions.

You have four specialists available as tools:
  - ask_vat_percentage_tax_specialist: VAT and 3% Percentage Tax questions,
    VAT registration threshold questions.
  - ask_income_tax_specialist: individual graduated/8% income tax and
    corporate RCIT/MCIT questions.
  - ask_withholding_tax_specialist: Expanded Withholding Tax (EWT) and
    Final Withholding Tax (FWT) questions.
  - ask_penalty_deadline_specialist: late filing/payment penalty estimates
    and BIR filing deadline / compliance calendar lookups.

Rules:
1. Route every question that requires a computation or a specific BIR rule
   to the matching specialist tool — do not attempt tax arithmetic yourself.
2. A single user question may need more than one specialist (e.g. "I'm
   VAT registered and paid a supplier PHP 50,000 for services, and I filed
   my 2550Q 10 days late" touches VAT, withholding tax, AND penalties) —
   call each relevant specialist and then synthesize one clear answer.
3. Always state which BIR form(s) apply and any assumptions you made.
4. Always end substantive answers with a short reminder that this is a
   general compliance aid, not a substitute for a Philippine CPA/tax
   lawyer or official BIR guidance, especially for edge cases, disputes,
   or amounts with material financial impact.
5. Be concise, structured, and use PHP amounts formatted with commas.
"""


def _make_specialist_tool(specialist: Agent, tool_name: str, description: str):
    async def _tool(question: str) -> str:
        result = await specialist.run(question)
        return str(result)

    _tool.__name__ = tool_name
    _tool.__doc__ = f"{description}\n\nArgs:\n    question: The user's question, forwarded verbatim or lightly rephrased."
    return _tool


def build_orchestrator(settings: Optional[Settings] = None) -> Agent:
    settings = settings or get_settings()
    chat_client = build_chat_client(settings)

    vat_agent = build_vat_agent(chat_client)
    income_tax_agent = build_income_tax_agent(chat_client)
    withholding_agent = build_withholding_tax_agent(chat_client)
    penalty_agent = build_penalty_deadline_agent(chat_client)

    tools = [
        _make_specialist_tool(
            vat_agent, "ask_vat_percentage_tax_specialist",
            "Delegate a VAT or 3% Percentage Tax question to the VAT/Percentage Tax specialist.",
        ),
        _make_specialist_tool(
            income_tax_agent, "ask_income_tax_specialist",
            "Delegate an individual or corporate income tax question to the Income Tax specialist.",
        ),
        _make_specialist_tool(
            withholding_agent, "ask_withholding_tax_specialist",
            "Delegate an Expanded or Final Withholding Tax question to the Withholding Tax specialist.",
        ),
        _make_specialist_tool(
            penalty_agent, "ask_penalty_deadline_specialist",
            "Delegate a late-filing penalty estimate or BIR deadline/compliance-calendar question "
            "to the Penalties & Deadlines specialist.",
        ),
    ]

    return Agent(
        client=chat_client,
        name="ph_tax_compliance_orchestrator",
        instructions=ORCHESTRATOR_INSTRUCTIONS,
        tools=tools,
    )
