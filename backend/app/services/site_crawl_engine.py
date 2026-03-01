"""
Site crawl engine (MODULE A): sitemap + BFS keşif, redirect chain/loop, orphan, depth, in/out link.

Tüm istekler hedef domain içinde kalır; robots.txt opsiyonel.
"""
import asyncio
import time
from dataclasses import dataclass
from collections import deque

import httpx

from app.config import get_settings
from app.services.url_utils import normalize_root_url, normalize_domain, is_same_domain
from app.services.crawler import (
    USER_AGENT,
    fetch_robots,
    fetch_sitemap_urls,
    extract_internal_links,
    _parse_page,
    RobotsResult,
)


@dataclass
class CrawlPageResult:
    """Tek sayfa crawl çıktısı (DB'ye yazılacak alanlar)."""
    url: str
    final_url: str | None
    status_code: int | None
    response_time_ms: int | None
    content_type: str | None
    depth: int
    redirect_chain: list[str]
    in_link_count: int
    out_link_count: int
    from_sitemap: bool
    is_broken: bool
    has_redirect_loop: bool
    title: str | None = None
    canonical_url: str | None = None
    noindex: bool = False
    nofollow: bool = False
    h1_first: str | None = None
    word_count: int | None = None
    meta_description: str | None = None


def _is_broken(status_code: int | None) -> bool:
    """4xx/5xx ise True."""
    if status_code is None:
        return True
    return 400 <= status_code < 600


def _build_redirect_chain(initial_url: str, response: httpx.Response) -> list[str]:
    """İstek URL'i + yönlendirme geçmişi + son URL."""
    chain = [initial_url]
    for r in response.history:
        chain.append(str(r.url))
    chain.append(str(response.url))
    return chain


def _has_redirect_loop(chain: list[str]) -> bool:
    """Aynı URL zincirde iki kez geçiyorsa döngü vardır."""
    return len(chain) != len(set(chain))


async def discover_urls_from_sitemap(
    site_url: str,
    respect_robots: bool,
    max_urls: int = 50000,
) -> tuple[list[str], RobotsResult | None]:
    """
    Sitemap (ve sitemap index) üzerinden URL listesi toplar.

    @param site_url Site kök URL
    @param respect_robots True ise robots.txt okunur, sadece sitemap URL'leri kullanılır
    @param max_urls Maksimum URL sayısı
    @return (sitemap'ten çıkan URL listesi, robots_result veya None)
    """
    root_url = normalize_root_url(site_url)
    domain = normalize_domain(site_url)
    robots_result = await fetch_robots(root_url) if respect_robots else None
    urls: list[str] = []
    seen: set[str] = set()
    sitemap_candidates = list(robots_result.sitemap_urls[:10]) if robots_result and robots_result.sitemap_urls else []
    if not sitemap_candidates:
        sitemap_candidates = [f"{root_url.rstrip('/')}/sitemap.xml", f"{root_url.rstrip('/')}/sitemap_index.xml", f"{root_url.rstrip('/')}/sitemap.xml"]

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=get_settings().crawl_request_timeout,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        for sitemap_url in sitemap_candidates:
            if len(urls) >= max_urls:
                break
            try:
                for u in await fetch_sitemap_urls(sitemap_url, client, max_urls - len(urls)):
                    if is_same_domain(u, domain) and u not in seen:
                        seen.add(u)
                        urls.append(u)
            except Exception:
                continue
        if not urls:
            urls.append(root_url.rstrip("/") or root_url)
    return urls[:max_urls], robots_result


async def run_bfs_crawl(
    site_url: str,
    initial_urls: list[str],
    max_pages: int,
    max_depth: int,
    respect_robots: bool,
    sitemap_url_set: set[str],
    delay: float,
    timeout: float,
) -> tuple[list[CrawlPageResult], list[tuple[int, str]]]:
    """
    BFS ile site crawl; sadece hedef domain.

    @param site_url Kök URL
    @param initial_urls BFS başlangıç URL'leri (genelde sitemap + ana sayfa)
    @param max_pages Maksimum sayfa sayısı
    @param max_depth Maksimum derinlik (0 = sadece initial)
    @param respect_robots robots.txt'e göre filtre (basit path disallow burada uygulanmaz; sadece sitemap kaynağı)
    @param sitemap_url_set Sitemap'te bulunan URL'ler (from_sitemap için)
    @param delay Sayfalar arası bekleme (saniye)
    @param timeout İstek başına timeout
    @return (sayfa sonuçları listesi, (source_page_id, target_url) link listesi)
    """
    root_url = normalize_root_url(site_url)
    domain = normalize_domain(site_url)
    results: list[CrawlPageResult] = []
    links_out: list[tuple[int, str]] = []  # (source_idx+1 will be page id later; we use 0-based then fix)
    url_to_result_index: dict[str, int] = {}
    seen: set[str] = set()
    queue: deque[tuple[str, int]] = deque()
    for u in initial_urls:
        u = u.strip().split("#")[0] or u
        if not u or not is_same_domain(u, domain):
            continue
        if u in seen:
            continue
        seen.add(u)
        queue.append((u, 0))

    settings = get_settings()
    req_timeout = timeout or settings.crawl_request_timeout
    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=req_timeout,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        while queue and len(results) < max_pages:
            url, depth = queue.popleft()
            if depth > max_depth:
                continue
            try:
                start = time.perf_counter()
                r = await client.get(url)
                elapsed_ms = int((time.perf_counter() - start) * 1000)
            except Exception:
                results.append(CrawlPageResult(
                    url=url,
                    final_url=url,
                    status_code=None,
                    response_time_ms=None,
                    content_type=None,
                    depth=depth,
                    redirect_chain=[url],
                    in_link_count=0,
                    out_link_count=0,
                    from_sitemap=url in sitemap_url_set,
                    is_broken=True,
                    has_redirect_loop=False,
                    title=None,
                    canonical_url=None,
                    noindex=False,
                    nofollow=False,
                    h1_first=None,
                    word_count=None,
                    meta_description=None,
                ))
                url_to_result_index[url] = len(results) - 1
                await asyncio.sleep(delay)
                continue

            chain = _build_redirect_chain(url, r)
            final = str(r.url)
            has_loop = _has_redirect_loop(chain)
            if final not in url_to_result_index:
                url_to_result_index[final] = len(results)
            idx = len(results)

            out_links: list[str] = []
            title = None
            canonical_url = None
            noindex = False
            nofollow = False
            h1_first = None
            word_count = None
            meta_description = None
            if r.status_code == 200 and ("text/html" in (r.headers.get("content-type") or "")):
                out_links = extract_internal_links(r.text, final, domain)
                for target in out_links:
                    links_out.append((idx, target))
                try:
                    parsed = _parse_page(r.text, final, root_url, domain)
                    title = parsed.title
                    canonical_url = parsed.canonical
                    noindex = parsed.noindex
                    nofollow = getattr(parsed, "nofollow", False)
                    h1_first = parsed.h1_h6[0] if parsed.h1_h6 else None
                    word_count = parsed.word_count
                    meta_description = parsed.meta_description
                except Exception:
                    pass

            ct = r.headers.get("content-type")
            content_type = ct.split(";")[0].strip() if ct else None
            results.append(CrawlPageResult(
                url=url,
                final_url=final,
                status_code=r.status_code,
                response_time_ms=elapsed_ms,
                content_type=content_type,
                depth=depth,
                redirect_chain=chain,
                in_link_count=0,
                out_link_count=len(out_links),
                from_sitemap=url in sitemap_url_set or final in sitemap_url_set,
                is_broken=_is_broken(r.status_code),
                has_redirect_loop=has_loop,
                title=title,
                canonical_url=canonical_url,
                noindex=noindex,
                nofollow=nofollow,
                h1_first=h1_first,
                word_count=word_count,
                meta_description=meta_description,
            ))
            url_to_result_index[url] = idx
            if final != url and final not in url_to_result_index:
                url_to_result_index[final] = idx

            for target in out_links:
                target = target.split("#")[0].strip()
                if not target or not is_same_domain(target, domain):
                    continue
                if target in seen:
                    continue
                if len(results) >= max_pages:
                    break
                seen.add(target)
                queue.append((target, depth + 1))

            await asyncio.sleep(delay)

    # in_link_count: kaç sayfa bu URL'e link veriyor
    for i, res in enumerate(results):
        count = sum(1 for _, t in links_out if t == res.url or t == res.final_url)
        results[i] = CrawlPageResult(
            url=res.url,
            final_url=res.final_url,
            status_code=res.status_code,
            response_time_ms=res.response_time_ms,
            content_type=res.content_type,
            depth=res.depth,
            redirect_chain=res.redirect_chain,
            in_link_count=count,
            out_link_count=res.out_link_count,
            from_sitemap=res.from_sitemap,
            is_broken=res.is_broken,
            has_redirect_loop=res.has_redirect_loop,
            title=res.title,
            canonical_url=res.canonical_url,
            noindex=res.noindex,
            nofollow=res.nofollow,
            h1_first=res.h1_first,
            word_count=res.word_count,
            meta_description=res.meta_description,
        )

    return results, links_out


def get_orphan_urls(sitemap_urls: list[str], crawled_urls: set[str]) -> list[str]:
    """Sitemap'te olup crawl grafında olmayan URL'ler."""
    crawled = crawled_urls
    return [u for u in sitemap_urls if u not in crawled]
