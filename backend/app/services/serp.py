"""
SERP API: Anahtar kelime için Google ilk 100 sıra.

SerpApi veya mock (API anahtarı yoksa) destekler.
"""
import asyncio
from dataclasses import dataclass
from urllib.parse import quote_plus
import httpx

from app.config import get_settings
from app.services.url_utils import normalize_domain


@dataclass
class SerpEntry:
    """Tek bir SERP sonucu."""
    position: int
    url: str
    domain: str
    title: str | None
    snippet: str | None


async def fetch_serp_serpapi(keyword: str, num: int = 100) -> list[SerpEntry]:
    """SerpApi ile ilk 100 sonuç (10 sayfa x 10)."""
    settings = get_settings()
    if not settings.serp_api_key:
        return []
    entries: list[SerpEntry] = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        for start in range(0, min(num, 100), 10):
            url = (
                "https://serpapi.com/search?"
                f"q={quote_plus(keyword)}"
                f"&api_key={settings.serp_api_key}"
                f"&start={start}"
                "&num=10"
            )
            try:
                r = await client.get(url)
                if r.status_code != 200:
                    break
                data = r.json()
                organic = data.get("organic_results") or []
                for i, item in enumerate(organic):
                    pos = start + i + 1
                    link = item.get("link") or ""
                    entries.append(SerpEntry(
                        position=pos,
                        url=link,
                        domain=normalize_domain(link),
                        title=item.get("title"),
                        snippet=item.get("snippet"),
                    ))
                if len(organic) < 10:
                    break
            except Exception:
                break
    return entries


async def fetch_serp_top_100(keyword: str) -> list[SerpEntry]:
    """
    Anahtar kelime için ilk 100 SERP sonucu.

    @param keyword Arama terimi
    @return SerpEntry listesi (en fazla 100)
    """
    settings = get_settings()
    if settings.serp_provider == "serpapi" and settings.serp_api_key:
        return await fetch_serp_serpapi(keyword, 100)
    return []


def find_domain_in_serp(entries: list[SerpEntry], target_domain: str) -> list[SerpEntry]:
    """
    İlk 100 sonuç içinde hedef domain'in geçtiği satırları döner.

    @param entries SERP listesi
    @param target_domain Normalize domain (örn. example.com)
    @return Eşleşen SerpEntry listesi
    """
    target = normalize_domain(target_domain)
    return [e for e in entries if e.domain == target]
