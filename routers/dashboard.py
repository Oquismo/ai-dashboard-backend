from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime

from services.openrouter_service import fetch_key_info
from database import store_openrouter_usage, get_latest_openrouter_usage, get_opencode_stats
from schemas import DashboardStats, OpenRouterUsage, OpenCodeStats

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


def get_api_key() -> str:
    import os
    key = os.getenv("OPENROUTER_API_KEY", "")
    if not key:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY not configured")
    return key


@router.get("/stats")
async def dashboard_stats(api_key: str = Depends(get_api_key)):
    """Unified dashboard stats — OpenRouter usage + OpenCode stats."""
    # OpenRouter: try cache first
    or_data = get_latest_openrouter_usage()
    if or_data is None:
        # Fallback: fetch live
        live = await fetch_key_info(api_key)
        if live:
            store_openrouter_usage(live)
            or_data = live

    or_usage = None
    if or_data:
        or_usage = OpenRouterUsage(
            usage=or_data.get("usage", 0),
            usage_daily=or_data.get("usage_daily", 0),
            usage_weekly=or_data.get("usage_weekly", 0),
            usage_monthly=or_data.get("usage_monthly", 0),
            limit=or_data.get("limit"),
            limit_remaining=or_data.get("limit_remaining"),
            label=or_data.get("label", ""),
            is_free_tier=or_data.get("is_free_tier", False),
            fetched_at=or_data.get("fetched_at", datetime.utcnow().isoformat()),
        )

    # OpenCode
    oc_stats_raw = get_opencode_stats()
    oc_stats = OpenCodeStats(
        total_sessions=oc_stats_raw["total_sessions"],
        total_messages=oc_stats_raw["total_messages"],
        models=oc_stats_raw["models"],
        providers=oc_stats_raw["providers"],
        recent_sessions=oc_stats_raw["recent_sessions"],
        last_sync=datetime.utcnow().isoformat(),
    )

    # Combined
    combined = {
        "total_requests": oc_stats_raw["total_messages"],
        "total_cost_usd": or_data.get("usage", 0) if or_data else 0,
        "active_providers": list(oc_stats_raw["providers"].keys()) + (["openrouter"] if or_data else []),
    }

    return DashboardStats(
        openrouter=or_usage,
        opencode=oc_stats,
        combined=combined,
    )
