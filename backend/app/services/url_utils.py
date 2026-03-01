"""
URL normalizasyonu ve domain çıkarımı.

Hedef site için kök URL ve domain üretir; karşılaştırma için tutarlı format.
"""
from urllib.parse import urlparse, urlunparse
import re


def normalize_domain(url: str) -> str:
    """
    URL'den domain çıkarır (www yok, küçük harf).

    @param url Herhangi bir URL
    @return Örn. example.com
    """
    parsed = urlparse(url if "://" in url else f"https://{url}")
    host = (parsed.netloc or parsed.path.split("/")[0]).lower()
    if host.startswith("www."):
        host = host[4:]
    return host or ""


def normalize_root_url(url: str) -> str:
    """
    Kök URL üretir: şema + host (www tercih edilmez), slash ile biter.

    @param url Kullanıcı girişi
    @return Örn. https://example.com/
    """
    s = url.strip()
    if not s:
        return ""
    if not re.match(r"^https?://", s, re.I):
        s = "https://" + s
    parsed = urlparse(s)
    host = (parsed.netloc or "").lower()
    if host.startswith("www."):
        host = host[4:]
    scheme = parsed.scheme or "https"
    return f"{scheme}://{host}/"


def is_same_domain(url: str, domain: str) -> bool:
    """URL'nin verilen domain'e ait olup olmadığını kontrol eder."""
    return normalize_domain(url) == normalize_domain(domain)
