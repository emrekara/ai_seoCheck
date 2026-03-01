"""
Basit istek sınırı: IP başına dakikada N istek.

SERP API kota tasarrufu ve aşırı kullanımı sınırlamak için.
Crawl POST için ayrı, daha düşük limit (config'den).
"""
import time
from threading import Lock
from fastapi import Request, HTTPException

from app.config import get_settings

# IP -> son istek zamanları
_request_times: dict[str, list[float]] = {}
_crawl_request_times: dict[str, list[float]] = {}
_lock = Lock()
MAX_REQUESTS_PER_MINUTE = 30
WINDOW_SECONDS = 60


def _clean_old(times: list[float], window: float = WINDOW_SECONDS) -> list[float]:
    now = time.time()
    return [t for t in times if now - t < window]


def check_rate_limit(request: Request) -> None:
    """IP başına dakikada MAX_REQUESTS_PER_MINUTE aşımında 429 döner."""
    ip = request.client.host if request.client else "unknown"
    with _lock:
        times = _request_times.get(ip, [])
        times = _clean_old(times)
        if len(times) >= MAX_REQUESTS_PER_MINUTE:
            raise HTTPException(status_code=429, detail="Çok fazla istek. Lütfen kısa süre sonra tekrar deneyin.")
        times.append(time.time())
        _request_times[ip] = times


def check_crawl_rate_limit(request: Request) -> None:
    """Crawl POST için IP başına dakikada N istek (config: crawl_post_rate_limit_per_minute)."""
    settings = get_settings()
    limit = getattr(settings, "crawl_post_rate_limit_per_minute", 5)
    ip = request.client.host if request.client else "unknown"
    with _lock:
        times = _crawl_request_times.get(ip, [])
        times = _clean_old(times)
        if len(times) >= limit:
            raise HTTPException(
                status_code=429,
                detail=f"Crawl isteği limiti aşıldı. Dakikada en fazla {limit} crawl başlatılabilir.",
            )
        times.append(time.time())
        _crawl_request_times[ip] = times
