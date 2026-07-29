import httpx
from datetime import datetime


async def fetch_key_info(api_key: str) -> dict | None:
    """Fetch API key usage info from OpenRouter."""
    if not api_key:
        return None

    url = "https://openrouter.ai/api/v1/key"
    headers = {
        "Authorization": f"Bearer {api_key}",
    }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            result = resp.json()
            data = result.get("data", {})
            return {
                "usage": data.get("usage", 0),
                "usage_daily": data.get("usage_daily", 0),
                "usage_weekly": data.get("usage_weekly", 0),
                "usage_monthly": data.get("usage_monthly", 0),
                "limit": data.get("limit"),
                "limit_remaining": data.get("limit_remaining"),
                "label": data.get("label", ""),
                "is_free_tier": data.get("is_free_tier", False),
            }
    except Exception as e:
        print(f"[openrouter_service] Error fetching key info: {e}")
        return None
