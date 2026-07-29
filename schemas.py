from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


# ─── OpenRouter ───────────────────────────────────────────────────────────────

class OpenRouterUsage(BaseModel):
    usage: float = 0
    usage_daily: float = 0
    usage_weekly: float = 0
    usage_monthly: float = 0
    limit: float | None = None
    limit_remaining: float | None = None
    label: str = ""
    is_free_tier: bool = False
    fetched_at: str = ""


# ─── OpenCode ─────────────────────────────────────────────────────────────────

class OpenCodeSession(BaseModel):
    session_id: str
    message_count: int = 0
    first_message: int = 0
    last_message: int = 0
    models: dict[str, int] = Field(default_factory=dict)
    providers: list[str] = Field(default_factory=list)


class OpenCodeStats(BaseModel):
    total_sessions: int = 0
    total_messages: int = 0
    models: dict[str, int] = Field(default_factory=dict)
    providers: dict[str, int] = Field(default_factory=dict)
    recent_sessions: list[OpenCodeSession] = Field(default_factory=list)
    last_sync: str = ""


class OpenCodeUploadResponse(BaseModel):
    status: str
    sessions_stored: int = 0
    messages_stored: int = 0


# ─── Dashboard ────────────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    openrouter: OpenRouterUsage | None = None
    opencode: OpenCodeStats | None = None
    combined: dict[str, Any] = Field(default_factory=dict)
