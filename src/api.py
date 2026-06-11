"""FastAPI REST API for the Creative Brief Agent.

Endpoints:
  POST /generate       — Submit campaign text, get complete creative blueprint
  GET  /health         — Health check
  GET  /channels       — List all 15 supported channels with specs
  GET  /hooks          — List all 9 psychological hooks
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .agent import run_agent
from .models import (
    CAMPAIGN_TYPE_CHANNELS,
    CHANNEL_SPECS,
    HOOKS_DB,
    CampaignInput,
    CampaignPackage,
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Creative Brief Generator Agent",
    description="Drop a campaign concept, get a complete production-ready creative blueprint — channel strategy, asset specs, creative briefs, and AI moodboards.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response ─────────────────────────────────────────────────────


class GenerateRequest(BaseModel):
    text: str = Field(min_length=10, max_length=2000, description="Campaign description in natural language")
    generate_moodboards: bool = True
    moodboard_count: int = Field(default=3, ge=1, le=5)


class GenerateResponse(BaseModel):
    success: bool
    package: Optional[CampaignPackage] = None
    errors: list[str] = Field(default_factory=list)
    generation_time_ms: float = 0.0


# ── Routes ─────────────────────────────────────────────────────────────────


@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.get("/channels")
async def channels():
    return [
        {
            "channel": ch.value,
            "dimensions": spec["dimensions"],
            "aspect_ratio": spec["aspect_ratio"],
            "format": spec["format"],
            "max_file_size_mb": spec["max_file_size_mb"],
            "placement": spec["placement"],
            "best_practices": spec["best_practices"],
        }
        for ch, spec in CHANNEL_SPECS.items()
    ]


@app.get("/hooks")
async def hooks():
    return [
        {
            "name": h.name,
            "type": h.hook_type.value,
            "description": h.description,
            "headline_templates": h.headline_templates,
            "works_best_for": h.works_best_for,
            "example": h.example,
        }
        for h in HOOKS_DB
    ]


@app.get("/campaign-types")
async def campaign_types():
    return {ct: [ch.value for ch in channels] for ct, channels in CAMPAIGN_TYPE_CHANNELS.items()}


@app.post("/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest):
    """Generate a complete creative blueprint from a campaign description."""
    t0 = time.perf_counter()
    try:
        package = await run_agent(req.text)
        elapsed = (time.perf_counter() - t0) * 1000
        return GenerateResponse(success=True, package=package, generation_time_ms=round(elapsed, 1))
    except Exception as exc:
        logger.exception("Generation failed")
        elapsed = (time.perf_counter() - t0) * 1000
        return GenerateResponse(success=False, errors=[str(exc)], generation_time_ms=round(elapsed, 1))


@app.on_event("startup")
async def startup():
    logger.info(f"Creative Brief Agent API started. {len(CHANNEL_SPECS)} channels, {len(HOOKS_DB)} hooks, {len(CAMPAIGN_TYPE_CHANNELS)} campaign types.")