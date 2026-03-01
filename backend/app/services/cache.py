"""
Basit önbellek: aynı site / aynı kelime tekrar analizinde son job_id dönülebilir.

In-memory TTL cache; production'da Redis kullanılabilir.
"""
import time
from threading import Lock

_cache: dict[str, tuple[int, float]] = {}  # key -> (job_id, expiry_ts)
_lock = Lock()
TTL_SECONDS = 300  # 5 dakika


def get_cached_site_job(site_url: str) -> int | None:
    """Site analizi için önbellekte tamamlanmış job_id var mı."""
    key = f"site:{site_url.strip().lower()}"
    with _lock:
        if key in _cache:
            jid, expiry = _cache[key]
            if time.time() < expiry:
                return jid
            del _cache[key]
    return None


def set_cached_site_job(site_url: str, job_id: int) -> None:
    """Site analizi tamamlandığında önbelleğe yaz."""
    key = f"site:{site_url.strip().lower()}"
    with _lock:
        _cache[key] = (job_id, time.time() + TTL_SECONDS)


def get_cached_keyword_job(site_url: str, keywords: tuple[str, ...]) -> int | None:
    """Anahtar kelime analizi için önbellekte job_id var mı."""
    key = f"kw:{site_url.strip().lower()}:{','.join(sorted(kw.strip().lower() for kw in keywords))}"
    with _lock:
        if key in _cache:
            jid, expiry = _cache[key]
            if time.time() < expiry:
                return jid
            del _cache[key]
    return None


def set_cached_keyword_job(site_url: str, keywords: tuple[str, ...], job_id: int) -> None:
    """Anahtar kelime analizi tamamlandığında önbelleğe yaz."""
    key = f"kw:{site_url.strip().lower()}:{','.join(sorted(kw.strip().lower() for kw in keywords))}"
    with _lock:
        _cache[key] = (job_id, time.time() + TTL_SECONDS)
