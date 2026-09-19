"""LangGraph orchestration.

Topology is a **supervisor / star pattern**: a central `supervisor` inspects the
shared state and dispatches to whichever specialist should run next; every
specialist reports back to the supervisor. Control flow is deterministic (based
on which state fields are populated and on tax-eligibility branches), while the
work *inside* each agent is where LLM reasoning happens.

A `human_review` node uses LangGraph's `interrupt()` to pause the run when the
profiler is unsure — the graph checkpoints, waits for a human answer, then resumes.

    START ──► supervisor ──► profiler ──► supervisor ──► ... ──► report ──► END
                  │
                  └──► human_review  (interrupt / resume)
"""

from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .agents import (
    computation_agent_node,
    deadline_agent_node,
    form_selector_node,
    profiler_node,
    regime_advisor_node,
    report_agent_node,
)
from .state import TaxComplianceState


def _supervisor(state: TaxComplianceState) -> dict:
    """Pass-through node; the routing decision lives in `_route`."""
    return {}


def _route(state: TaxComplianceState) -> str:
    """Decide the next node from what the state already contains."""
    if state.get("needs_human_review"):
        return "human_review"
    if state.get("profile") is None:
        return "profiler"
    if state.get("regime") is None:
        return "regime_advisor"
    if state.get("forms") is None:
        return "form_selector"
    if state.get("calendar") is None:
        return "deadline_agent"
    if state.get("computation") is None:
        return "computation_agent"
    if state.get("report") is None:
        return "report_agent"
    return END


def _human_review(state: TaxComplianceState) -> dict:
    """Pause for a human to supply missing/uncertain profile fields.

    On resume, the caller provides a dict of corrections which are merged into the
    profile. We clear the review flag to guarantee forward progress.
    """
    profile = state["profile"]
    answer = interrupt({
        "reason": "profile_incomplete_or_low_confidence",
        "missing_fields": profile.missing_fields,
        "current_profile": profile.model_dump(),
        "instruction": "Provide a JSON object of corrections, e.g. "
                       '{"estimated_gross_annual": 900000, "is_vat_registered": false}',
    })

    updated = profile.model_copy(update=answer) if isinstance(answer, dict) else profile
    updated.missing_fields = []
    updated.confidence = max(updated.confidence, 0.9)

    return {"profile": updated, "needs_human_review": False}


def build_graph(checkpointer: MemorySaver | None = None):
    """Compile and return the runnable orchestration graph."""
    g = StateGraph(TaxComplianceState)

    g.add_node("supervisor", _supervisor)
    g.add_node("human_review", _human_review)
    g.add_node("profiler", profiler_node)
    g.add_node("regime_advisor", regime_advisor_node)
    g.add_node("form_selector", form_selector_node)
    g.add_node("deadline_agent", deadline_agent_node)
    g.add_node("computation_agent", computation_agent_node)
    g.add_node("report_agent", report_agent_node)

    g.add_edge(START, "supervisor")
    g.add_conditional_edges(
        "supervisor",
        _route,
        {
            "human_review": "human_review",
            "profiler": "profiler",
            "regime_advisor": "regime_advisor",
            "form_selector": "form_selector",
            "deadline_agent": "deadline_agent",
            "computation_agent": "computation_agent",
            "report_agent": "report_agent",
            END: END,
        },
    )

    # Every specialist reports back to the supervisor.
    for node in [
        "human_review", "profiler", "regime_advisor",
        "form_selector", "deadline_agent", "computation_agent", "report_agent",
    ]:
        g.add_edge(node, "supervisor")

    return g.compile(checkpointer=checkpointer or MemorySaver())
