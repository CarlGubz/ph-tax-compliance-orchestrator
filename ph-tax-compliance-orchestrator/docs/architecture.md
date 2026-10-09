# Architecture

```
                                ┌─────────────────────────────┐
                                │        Frontend (SPA)       │
                                │  frontend/public/*.html/js  │
                                │  Chat · Calculators · Cal.  │
                                └───────────────┬──────────────┘
                                                │ REST (fetch)
                                                ▼
                                ┌─────────────────────────────┐
                                │        FastAPI backend       │
                                │        backend/app/main.py   │
                                │  /api/chat   /api/tools/*    │
                                └───────────────┬──────────────┘
                                                │
                    ┌───────────────────────────┴───────────────────────────┐
                    ▼                                                        ▼
      ┌─────────────────────────────┐                       ┌─────────────────────────────┐
      │   Microsoft Agent Framework  │                       │   Deterministic tax tools    │
      │        Orchestrator          │  ── calls as tools ──▶│    backend/app/tools/        │
      │  ph_tax_compliance_orch...   │                       │      tax_tools.py            │
      └───────────────┬───────────────┘                       │  (pure Python, unit-tested)  │
                       │ delegates via                        └─────────────────────────────┘
                       │ agent-as-tool pattern                                ▲
        ┌──────────────┼──────────────┬──────────────┐                       │
        ▼              ▼              ▼              ▼                       │
   ┌─────────┐   ┌───────────┐  ┌────────────┐  ┌────────────┐               │
   │   VAT/  │   │  Income   │  │Withholding │  │ Penalties/ │───calls tools─┘
   │  %-Tax  │   │    Tax    │  │    Tax     │  │ Deadlines  │
   │ agent   │   │  agent    │  │   agent    │  │   agent    │
   └─────────┘   └───────────┘  └────────────┘  └────────────┘
        │              │              │              │
        └──────────────┴──────────────┴──────────────┘
                       │
                       ▼
         ┌───────────────────────────────┐
         │   Chat Client (provider-      │
         │   agnostic Agent Framework    │
         │   ChatClientProtocol)          │
         │  Azure OpenAI · OpenAI ·       │
         │  local (Ollama/vLLM/etc.)      │
         └───────────────────────────────┘
```

## Design decisions

**The LLM never does arithmetic.** Every number a specialist agent
reports comes from a call to a plain, type-annotated Python function in
`backend/app/tools/tax_tools.py`. Those functions have zero dependency
on any LLM/agent library and are covered by `backend/tests/test_tax_tools.py`.
This is the single most important property of a *compliance* agent: the
model's job is to understand the request, pick the right rule/tool, and
explain the result in plain language — not to "remember" a tax rate.

**Orchestrator + specialists, not one giant prompt.** A single agent
carrying instructions for VAT, income tax, withholding tax, and
penalties in one system prompt gets harder to maintain and more prone to
misapplying a rule from the wrong domain as it grows. Microsoft Agent
Framework's `ChatAgent` supports exposing another agent as a callable
tool ("agent-as-tool"); the orchestrator's tool list is four specialists,
each with a narrow instructions block and only the tools relevant to its
domain. This mirrors how a real compliance/accounting team is organized
and keeps each prompt small, auditable, and independently testable.

**Provider-agnostic by construction.** `backend/app/agents/chat_client.py`
is the only place that knows about Azure OpenAI vs. OpenAI vs. a local
OpenAI-compatible endpoint. Everything above that line (`specialists.py`,
`orchestrator.py`, the API layer) is unaware of which provider is in use.
This is what makes "runs locally, deployable to Azure, AWS, or
DigitalOcean" a one-environment-variable decision (`MODEL_PROVIDER`)
rather than a code fork.

**Two API tiers on purpose.** `/api/chat` is the conversational surface.
`/api/tools/*` exposes the exact same deterministic functions directly,
with no LLM in the loop, for callers that need guaranteed, reproducible
numbers (a back-office batch job, an audit, the frontend's instant
calculator forms). Both tiers share one implementation, so there's no
risk of the "chat answer" and the "calculator answer" drifting apart.

**Session/thread management is a one-file seam.** `session_manager.py`
keeps an Agent Framework `AgentThread` per `session_id` in memory. For a
multi-instance production deployment (several backend replicas behind a
load balancer), swap the in-memory dict for a Redis-backed store — the
`get_or_create_thread` / `drop_session` interface doesn't need to change.

## Compliance domains covered

| Domain | Specialist agent | Tools | BIR forms referenced |
|---|---|---|---|
| VAT & Percentage Tax | `vat_percentage_tax_agent` | `compute_vat`, `compute_percentage_tax` | 2550Q, 2551Q |
| Income Tax | `income_tax_agent` | `compute_individual_income_tax`, `compute_8_percent_tax`, `compute_corporate_income_tax` | 1701, 1701Q, 1702-RT, 1702Q |
| Withholding Tax | `withholding_tax_agent` | `compute_expanded_withholding_tax`, `compute_final_withholding_tax` | 0619-E/F, 1601-EQ/FQ, 2306, 2307 |
| Penalties & Deadlines | `penalty_deadline_agent` | `compute_late_filing_penalty`, `list_upcoming_bir_deadlines`, `get_form_details` | Sec. 248-249 NIRC; full recurring BIR calendar |

See `backend/app/core/tax_rules.py` for the exact rates, brackets, and
thresholds encoded, each with its legal reference.
