"""Central configuration and the shared LLM factory.

Everything tunable lives here so agents stay declarative. The LLM is created
once via ``init_chat_model`` and cached, which lets you swap providers by
changing a single environment variable (``TAX_AGENT_MODEL``).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from functools import lru_cache

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings resolved from the environment."""

    model: str = os.getenv("TAX_AGENT_MODEL", "anthropic:claude-3-5-sonnet-latest")
    temperature: float = float(os.getenv("TAX_AGENT_TEMPERATURE", "0"))
    tax_year: int = int(os.getenv("TAX_AGENT_YEAR") or date.today().year)

    # Statutory thresholds / rates (Philippine tax code, TRAIN-era baseline).
    # These are configurable on purpose — BIR issuances change and every
    # figure below should be verified against the latest RR/RMC before use.
    vat_threshold: float = 3_000_000.0          # gross annual VAT registration threshold
    eight_percent_allowance: float = 250_000.0  # income exempt under the 8% option (pure SEP)
    percentage_tax_rate: float = 0.03           # non-VAT business tax
    vat_rate: float = 0.12
    eight_percent_rate: float = 0.08

    # Confidence below which the profiler hands off to a human reviewer.
    review_confidence_floor: float = 0.60


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


@lru_cache(maxsize=1)
def get_llm():
    """Return a cached chat model. Provider is inferred from the model string."""
    s = get_settings()
    return init_chat_model(s.model, temperature=s.temperature)
