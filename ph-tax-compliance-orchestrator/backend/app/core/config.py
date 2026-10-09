"""
Application configuration.

All values are read from environment variables (see .env.example). The
orchestrator is model-provider agnostic: it can talk to Azure OpenAI,
plain OpenAI, or any OpenAI-compatible local endpoint (e.g. Ollama,
LM Studio, vLLM) so the whole stack can run fully offline for
development/demo purposes.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Literal, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=os.getenv("ENV_FILE", ".env"), env_file_encoding="utf-8", extra="ignore")

    # --- General ---
    app_name: str = "PH Tax Compliance Orchestrator"
    environment: Literal["local", "azure", "aws", "digitalocean"] = "local"
    api_prefix: str = "/api"
    cors_origins: list[str] = ["*"]

    # --- Model provider selection ---
    # "azure_openai" | "openai" | "local" (any OpenAI-compatible endpoint, e.g. Ollama)
    model_provider: Literal["azure_openai", "openai", "local", "anthropic"] = "local"

    # OpenAI / OpenAI-compatible (also used for "local" provider)
    openai_api_key: Optional[str] = Field(default=None)
    openai_base_url: Optional[str] = Field(default="http://localhost:11434/v1")
    openai_model: str = Field(default="llama3.1")

    # Anthropic
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-sonnet-5-5"

    # Azure OpenAI
    azure_openai_endpoint: Optional[str] = None
    azure_openai_api_key: Optional[str] = None
    azure_openai_deployment: Optional[str] = None
    azure_openai_api_version: str = "2024-10-21"

    # --- Persistence (optional; falls back to in-memory) ---
    database_url: Optional[str] = None

    # --- Auth (optional simple API key gate for hosted deployments) ---
    api_auth_key: Optional[str] = None

    # --- BIR reference data revision ---
    bir_ruleset_year: int = 2026


@lru_cache
def get_settings() -> Settings:
    return Settings()
