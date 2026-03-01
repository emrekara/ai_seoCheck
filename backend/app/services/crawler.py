"""
Site crawler: robots.txt, sitemap, sayfa çekimi ve HTML parse.

Rate limit ve User-Agent ile saygılı tarama.
"""
import asyncio
import re
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET

import httpx
from bs4 import BeautifulSoup

from app.config import get_settings
from app.services.url_utils import normalize_root_url, normalize_domain, is_same_domain

USER_AGENT = "SEO-Analysis-Bot/1.0 (+https://github.com/seo-analysis)"


@dataclass
class RobotsResult:
    """robots.txt sonucu."""
    status_code: int | None
    content: str | None
    sitemap_urls: list[str] = field(default_factory=list)


@dataclass
class PageData:
    """Tek sayfa crawl çıktısı."""
    url: str
    status_code: int | None
    title: str | None
    meta_description: str | None
    canonical: str | None
    noindex: bool
    h1_h6: list[str]
    word_count: int
    internal_links: int
    external_links: int
    json_ld_types: list[str]
    response_time_ms: int | None = None
    content_type: str | None = None
    nofollow: bool = False
    body_text_snippet: str | None = None


async def fetch_robots(root_url: str) -> RobotsResult:
    """
    robots.txt indirir ve sitemap URL'lerini parse eder.

    @param root_url Kök URL (https://example.com/)
    @return RobotsResult
    """
    url = urljoin(root_url, "/robots.txt")
    sitemap_urls: list[str] = []
    content: str | None = None
    status_code: int | None = None
    async with httpx.AsyncClient(follow_redirects=True, timeout=15.0, headers={"User-Agent": USER_AGENT}) as client:
        try:
            r = await client.get(url)
            status_code = r.status_code
            if r.status_code == 200:
                content = r.text
                for line in content.splitlines():
                    line = line.strip()
                    if line.upper().startswith("SITEMAP:"):
                        sitemap_urls.append(line.split(":", 1)[1].strip())
        except Exception:
            pass
    return RobotsResult(status_code=status_code, content=content, sitemap_urls=sitemap_urls)


def _extract_urls_from_sitemap_xml(body: str, base_url: str) -> list[str]:
    """Sitemap XML'den URL listesi çıkarır (urlset veya sitemapindex)."""
    urls: list[str] = []
    try:
        root = ET.fromstring(body)
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        for loc in root.findall(".//sm:url/sm:loc", ns):
            if loc is not None and loc.text:
                urls.append(loc.text.strip())
        for loc in root.findall(".//sm:sitemap/sm:loc", ns):
            if loc is not None and loc.text:
                urls.append(loc.text.strip())
        if not urls:
            for loc in root.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
                if loc is not None and loc.text:
                    urls.append(loc.text.strip())
        if not urls:
            for loc in root.findall(".//loc"):
                if loc is not None and loc.text:
                    urls.append(loc.text.strip())
    except ET.ParseError:
        pass
    return urls


async def fetch_sitemap_urls(sitemap_url: str, client: httpx.AsyncClient, max_urls: int) -> list[str]:
    """Tek bir sitemap URL'sinden URL'leri toplar; sitemap index ise ilk seviye alt sitemapları da dener."""
    all_urls: list[str] = []
    try:
        r = await client.get(sitemap_url)
        if r.status_code != 200:
            return []
        urls = _extract_urls_from_sitemap_xml(r.text, sitemap_url)
        for u in urls:
            if len(all_urls) >= max_urls:
                break
            if u.endswith(".xml") or "sitemap" in u.lower():
                sub = await fetch_sitemap_urls(u, client, max_urls - len(all_urls))
                all_urls.extend(sub)
            else:
                all_urls.append(u)
    except Exception:
        pass
    return all_urls[:max_urls]


async def get_crawl_urls(root_url: str, robots_result: RobotsResult, max_urls: int) -> list[str]:
    """Sitemap'ten ve ana sayfadan crawl edilecek URL listesi üretir."""
    domain = normalize_domain(root_url)
    seen: set[str] = set()
    urls: list[str] = []

    async with httpx.AsyncClient(follow_redirects=True, timeout=15.0, headers={"User-Agent": USER_AGENT}) as client:
        for sitemap_url in robots_result.sitemap_urls[:5]:
            if len(urls) >= max_urls:
                break
            for u in await fetch_sitemap_urls(sitemap_url, client, max_urls):
                if u not in seen and is_same_domain(u, domain):
                    seen.add(u)
                    urls.append(u)
        if not urls:
            urls.append(root_url.rstrip("/") or root_url)
        return urls[:max_urls]


def _parse_page(html: str, page_url: str, root_url: str, domain: str) -> PageData:
    """HTML'den SEO alanlarını parse eder."""
    soup = BeautifulSoup(html, "lxml")
    title = None
    meta_desc = None
    if soup.title and soup.title.string:
        title = soup.title.string.strip()[:512]
    meta = soup.find("meta", attrs={"name": re.compile(r"description", re.I)})
    if meta and meta.get("content"):
        meta_desc = meta.get("content", "").strip()[:2048]
    canonical = None
    link_canonical = soup.find("link", attrs={"rel": re.compile(r"canonical", re.I)})
    if link_canonical and link_canonical.get("href"):
        canonical = urljoin(page_url, link_canonical["href"]).strip()[:2048]
    noindex = False
    nofollow = False
    robots = soup.find("meta", attrs={"name": re.compile(r"robots", re.I)})
    if robots and robots.get("content"):
        content = robots.get("content", "").lower()
        noindex = "noindex" in content
        nofollow = "nofollow" in content
    h1_h6: list[str] = []
    for tag in soup.find_all(re.compile(r"^h[1-6]$", re.I)):
        if tag.get_text():
            h1_h6.append(tag.get_text().strip()[:512])
    body = soup.find("body")
    word_count = 0
    body_text_snippet: str | None = None
    if body:
        body_full_text = body.get_text(separator=" ", strip=True)
        word_count = len(body_full_text.split())
        body_text_snippet = body_full_text[:5000] or None
    internal = 0
    external = 0
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith("#") or href.startswith("javascript:"):
            continue
        full = urljoin(page_url, href)
        if is_same_domain(full, domain):
            internal += 1
        else:
            external += 1
    json_ld_types: list[str] = []
    for script in soup.find_all("script", type=re.compile(r"application/ld\+json", re.I)):
        if script.string:
            try:
                import json
                data = json.loads(script.string)
                if isinstance(data, dict) and data.get("@type"):
                    json_ld_types.append(str(data["@type"]))
                elif isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and item.get("@type"):
                            json_ld_types.append(str(item["@type"]))
            except Exception:
                pass
    return PageData(
        url=page_url,
        status_code=None,
        title=title,
        meta_description=meta_desc,
        canonical=canonical,
        noindex=noindex,
        h1_h6=h1_h6,
        word_count=word_count,
        internal_links=internal,
        external_links=external,
        json_ld_types=json_ld_types,
        nofollow=nofollow,
        body_text_snippet=body_text_snippet,
    )


def extract_internal_links(html: str, page_url: str, domain: str) -> list[str]:
    """
    HTML'den hedef domain'e ait internal link URL'lerini çıkarır (tekilleştirilmiş).

    @param html Sayfa HTML
    @param page_url Sayfa URL'i (relative href'leri mutlak yapmak için)
    @param domain Hedef domain (örn. example.com)
    @return Normalize edilmiş internal URL listesi (tekrarsız sıra korunur)
    """
    soup = BeautifulSoup(html, "lxml")
    seen: set[str] = set()
    urls: list[str] = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith("#") or href.startswith("javascript:"):
            continue
        full = urljoin(page_url, href)
        # Fragment'i kaldır
        if "#" in full:
            full = full.split("#")[0]
        if not is_same_domain(full, domain):
            continue
        if full not in seen:
            seen.add(full)
            urls.append(full)
    return urls


async def fetch_page(client: httpx.AsyncClient, url: str, root_url: str, domain: str) -> PageData:
    """Tek sayfa çeker ve parse eder; response_time_ms ve content_type doldurulur."""
    try:
        start = time.perf_counter()
        r = await client.get(url)
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        data = _parse_page(r.text, url, root_url, domain)
        data.status_code = r.status_code
        data.response_time_ms = elapsed_ms
        ct = r.headers.get("content-type")
        data.content_type = ct.split(";")[0].strip() if ct else None
        return data
    except Exception:
        return PageData(
            url=url,
            status_code=None,
            title=None,
            meta_description=None,
            canonical=None,
            noindex=False,
            h1_h6=[],
            word_count=0,
            internal_links=0,
            external_links=0,
            json_ld_types=[],
            nofollow=False,
        )


async def crawl_site(site_url: str) -> tuple[RobotsResult, list[PageData]]:
    """
    Site crawl: robots.txt, sitemap, sayfalar.

    @param site_url Kullanıcı girdisi (örn. https://example.com)
    @return (RobotsResult, list[PageData])
    """
    settings = get_settings()
    root_url = normalize_root_url(site_url)
    domain = normalize_domain(site_url)
    robots_result = await fetch_robots(root_url)
    urls = await get_crawl_urls(root_url, robots_result, settings.max_urls_per_site)
    if not urls and root_url:
        urls = [root_url.rstrip("/") or root_url]
    delay = settings.crawl_delay_seconds
    pages: list[PageData] = []
    async with httpx.AsyncClient(follow_redirects=True, timeout=20.0, headers={"User-Agent": USER_AGENT}) as client:
        for u in urls:
            page = await fetch_page(client, u, root_url, domain)
            pages.append(page)
            await asyncio.sleep(delay)
    return robots_result, pages


async def crawl_single_page(url: str) -> tuple[RobotsResult, list[PageData]]:
    """
    Sadece verilen URL'i tarar; sitemap/robots yok, tek sayfa.

    @param url Analiz edilecek tek sayfa URL'i
    @return (dummy RobotsResult, [PageData])
    """
    root_url = normalize_root_url(url)
    domain = normalize_domain(url)
    async with httpx.AsyncClient(follow_redirects=True, timeout=20.0, headers={"User-Agent": USER_AGENT}) as client:
        page = await fetch_page(client, url, root_url, domain)
    dummy_robots = RobotsResult(status_code=None, content=None, sitemap_urls=[])
    return dummy_robots, [page]
