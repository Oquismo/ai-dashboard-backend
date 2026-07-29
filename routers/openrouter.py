from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime

from services.openrouter_service import fetch_key_info
from database import store_openrouter_usage, get_latest_openrouter_usage
from schemas import OpenRouterUsage

router = APIRouter(prefix="/api/v1/openrouter", tags=["openrouter"])


def get_api_key() -> str:
    import os
    key = os.getenv("OPENROUTER_API_KEY", "")
    if not key:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY not configured")
    return key


@router.get("/usage")
async def get_usage(api_key: str = Depends(get_api_key)):
    """Get OpenRouter usage (cached DB + live fetch)."""
    cached = get_latest_openrouter_usage()
    return {"data": cached}


@router.get("/refresh")
async def refresh_usage(api_key: str = Depends(get_api_key)):
    """Force refresh OpenRouter usage from the live API."""
    data = await fetch_key_info(api_key)
    if data is None:
        raise HTTPException(status_code=502, detail="Failed to fetch from OpenRouter API")

    store_openrouter_usage(data)
    latest = get_latest_openrouter_usage()
    return {"status": "ok", "data": latest}
