from fastapi import APIRouter, HTTPException
from datetime import datetime

from database import store_opencode_data, get_opencode_stats
from schemas import OpenCodeStats, OpenCodeUploadResponse

router = APIRouter(prefix="/api/v1/opencode", tags=["opencode"])


@router.post("/upload")
async def upload_opencode_data(data: dict) -> OpenCodeUploadResponse:
    """Receive OpenCode usage data from the sync script."""
    sessions_stored, messages_stored = store_opencode_data(data)
    return OpenCodeUploadResponse(
        status="ok",
        sessions_stored=sessions_stored,
        messages_stored=messages_stored,
    )


@router.get("/stats")
async def opencode_stats() -> OpenCodeStats:
    """Get aggregated OpenCode stats from stored data."""
    stats = get_opencode_stats()
    return OpenCodeStats(
        total_sessions=stats["total_sessions"],
        total_messages=stats["total_messages"],
        models=stats["models"],
        providers=stats["providers"],
        recent_sessions=stats["recent_sessions"],
        last_sync=datetime.utcnow().isoformat(),
    )
