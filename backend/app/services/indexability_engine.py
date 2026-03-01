"""
Indexability engine (MODULE B): canonical, noindex, x-robots, duplicate title/H1, near-duplicate.

Crawl sonuçları (CrawlPage) üzerinden çalışır; harici istek yok.
"""
from collections import defaultdict
from app.services.url_utils import normalize_domain


def _normalize_for_similarity(s: str | None) -> str:
    if not s:
        return ""
    return " ".join((s or "").lower().split())[:500]


def _simple_similarity(a: str, b: str) -> float:
    """Jaccard benzerliği (kelime seti)."""
    if not a or not b:
        return 0.0
    wa, wb = set(a.split()), set(b.split())
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / len(wa | wb)


def analyze_pages(
    pages: list[dict],
    sitemap_urls: list[str] | None = None,
) -> list[dict]:
    """
    Crawl sayfa listesi için indexability sorunları üretir.

    @param pages [{"url", "final_url", "title", "canonical_url", "noindex", "nofollow", "h1_first", ...}, ...]
    @param sitemap_urls Sitemap'te olan URL'ler (opsiyonel)
    @return [{"url", "issue_type", "severity", "detail", "canonical_target", "is_duplicate"}, ...]
    """
    sitemap_set = set(sitemap_urls or [])
    issues: list[dict] = []
    title_to_urls: dict[str, list[str]] = defaultdict(list)
    h1_to_urls: dict[str, list[str]] = defaultdict(list)

    for p in pages:
        url = p.get("url") or p.get("final_url") or ""
        final = p.get("final_url") or url
        title = (p.get("title") or "").strip()
        canonical_url = (p.get("canonical_url") or "").strip()
        noindex = p.get("noindex") or False
        nofollow = p.get("nofollow") or False
        h1_first = (p.get("h1_first") or "").strip()

        if noindex:
            issues.append({
                "url": url,
                "issue_type": "noindex",
                "severity": "critical",
                "detail": "Sayfa noindex ile işaretlenmiş; indekslenmeyebilir.",
                "canonical_target": None,
                "is_duplicate": False,
            })
        if nofollow:
            issues.append({
                "url": url,
                "issue_type": "nofollow",
                "severity": "warning",
                "detail": "Sayfa nofollow ile işaretlenmiş; linkler takip edilmeyebilir.",
                "canonical_target": None,
                "is_duplicate": False,
            })
        if canonical_url and canonical_url != final and canonical_url != url:
            issues.append({
                "url": url,
                "issue_type": "canonical_mismatch",
                "severity": "warning",
                "detail": f"Canonical farklı bir URL'e işaret ediyor: {canonical_url}",
                "canonical_target": canonical_url,
                "is_duplicate": False,
            })
        if not canonical_url and not noindex:
            issues.append({
                "url": url,
                "issue_type": "canonical_missing",
                "severity": "improvement",
                "detail": "Canonical etiketi yok; özellikle parametreli/çoklu URL'lerde önerilir.",
                "canonical_target": None,
                "is_duplicate": False,
            })
        if title:
            title_to_urls[title].append(url)
        if h1_first:
            h1_to_urls[h1_first].append(url)

    for title, urls in title_to_urls.items():
        if len(urls) > 1:
            for u in urls:
                issues.append({
                    "url": u,
                    "issue_type": "duplicate_title",
                    "severity": "warning",
                    "detail": f"Aynı title {len(urls)} sayfada kullanılıyor.",
                    "canonical_target": None,
                    "is_duplicate": True,
                })
    for h1, urls in h1_to_urls.items():
        if len(urls) > 1:
            for u in urls:
                issues.append({
                    "url": u,
                    "issue_type": "duplicate_h1",
                    "severity": "warning",
                    "detail": f"Aynı H1 {len(urls)} sayfada kullanılıyor.",
                    "canonical_target": None,
                    "is_duplicate": True,
                })

    titles_norm = [_normalize_for_similarity(p.get("title")) for p in pages]
    for i, p in enumerate(pages):
        url = p.get("url") or p.get("final_url") or ""
        ti = titles_norm[i]
        if not ti:
            continue
        for j, other in enumerate(pages):
            if i >= j:
                continue
            if _simple_similarity(ti, titles_norm[j]) >= 0.85:
                issues.append({
                    "url": url,
                    "issue_type": "near_duplicate",
                    "severity": "improvement",
                    "detail": f"Başlık benzerliği yüksek (near-duplicate riski).",
                    "canonical_target": None,
                    "is_duplicate": True,
                })
                break

    return issues
