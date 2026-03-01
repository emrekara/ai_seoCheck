"""
PageSpeed Insights API entegrasyonu.

Ana sayfa için Core Web Vitals ve öneriler (API anahtarı varsa).
"""
import httpx
from app.config import get_settings


async def fetch_pagespeed(url: str) -> dict | None:
    """
    PageSpeed Insights API ile sayfa performans verisi.

    @param url Sayfa URL
    @return API yanıtından özet (performance, accessibility, seo skorları) veya None
    """
    settings = get_settings()
    if not settings.pagespeed_api_key:
        return None
    api_url = (
        "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
        f"?url={url}"
        f"&key={settings.pagespeed_api_key}"
    )
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.get(api_url)
            if r.status_code != 200:
                return None
            data = r.json()
            lighthouse = data.get("lighthouseResult") or {}
            categories = lighthouse.get("categories") or {}
            return {
                "performance": (categories.get("performance") or {}).get("score"),
                "accessibility": (categories.get("accessibility") or {}).get("score"),
                "seo": (categories.get("seo") or {}).get("score"),
                "best_practices": (categories.get("best-practices") or {}).get("score"),
            }
    except Exception:
        return None
