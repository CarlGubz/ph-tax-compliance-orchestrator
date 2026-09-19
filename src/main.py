"""CLI runner.

Usage:
    python -m src.main                      # runs the built-in sample scenario
    python -m src.main --input "..."        # your own free-text intake
    python -m src.main --lang taglish       # Taglish final report

If the profiler is unsure, the run pauses and prompts you for corrections
(as JSON), then resumes — demonstrating the human-in-the-loop gate.
"""

from __future__ import annotations

import argparse
import json
import uuid

from langgraph.types import Command

from .graph import build_graph

SAMPLE_INPUT = (
    "Hi, I'm a freelance graphic designer based in Cavite. Ako ay registered as "
    "self-employed sa BIR. Last year kumita ako ng around 900,000 pesos from "
    "clients, and my expenses (software, internet, laptop) were about 150,000. "
    "Hindi ako VAT-registered and wala akong employees."
)


def _print_report(state: dict) -> None:
    print("\n" + "=" * 74)
    print("EXECUTION TRACE")
    print("=" * 74)
    for m in state.get("messages", []):
        content = getattr(m, "content", "")
        if content and content.startswith("["):
            print(" •", content)

    print("\n" + "=" * 74)
    print("COMPLIANCE REPORT")
    print("=" * 74)
    print(state.get("report", "(no report produced)"))


def run(raw_input: str, language: str) -> dict:
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    initial = {
        "raw_input": raw_input,
        "language": language,
        "needs_human_review": False,
        "errors": [],
    }

    result = graph.invoke(initial, config=config)

    # Human-in-the-loop: resume until no interrupts remain.
    while "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        print("\n⏸  HUMAN REVIEW REQUIRED")
        print("   Reason:", payload["reason"])
        print("   Missing:", payload.get("missing_fields") or "(low confidence)")
        print("  ", payload["instruction"])
        raw = input("\n   Corrections JSON > ").strip()
        try:
            corrections = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            print("   Could not parse JSON; continuing with current profile.")
            corrections = {}
        result = graph.invoke(Command(resume=corrections), config=config)

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="BIR Tax Compliance Orchestrator")
    parser.add_argument("--input", default=SAMPLE_INPUT, help="Free-text taxpayer description.")
    parser.add_argument("--lang", default="en", choices=["en", "taglish"])
    args = parser.parse_args()

    state = run(args.input, args.lang)
    _print_report(state)


if __name__ == "__main__":
    main()
