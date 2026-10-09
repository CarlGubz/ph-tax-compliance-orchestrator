"""
FastAPI application entrypoint for the PH Tax Compliance Orchestrator.

Run locally:
    uvicorn app.main:app --reload --port 8000

Run in a container (see deploy/docker/Dockerfile.backend):
    uvicorn app.main:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description=(
        "An agentic orchestrator, built with Microsoft Agent Framework, that "
        "helps Philippine businesses and professionals with BIR tax "
        "compliance: VAT/Percentage Tax, Income Tax, Withholding Tax, "
        "penalty estimation, and the filing deadline calendar."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "status": "running",
        "environment": settings.environment,
        "docs": "/docs",
    }
