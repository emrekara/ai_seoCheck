"""
Technical SEO engine (MODULE C): kural tabanlı skor 0-100, critical/warning/improvement.
"""
from dataclasses import dataclass, field


@dataclass
class PageScoreResult:
    """Tek sayfa skor çıktısı."""
    url: str
    score: int
    issues: list[dict] = field(default_factory=list)


def score_page(p: dict) -> PageScoreResult:
    """
    Tek sayfa için teknik SEO skoru (0-100) ve sorun listesi.
    Sadece kural tabanlı; AI/LLM yok.
    """
    issues: list[dict] = []
    deductions = 0
    title = (p.get("title") or "").strip()
    meta = (p.get("meta_description") or "").strip()
    word_count = p.get("word_count") or 0
    in_links = p.get("in_link_count") or 0
    out_links = p.get("out_link_count") or 0

    # Title length (ideal 50-60)
    if not title:
        issues.append({"type": "title_missing", "severity": "critical", "detail": "Title eksik."})
        deductions += 25
    else:
        L = len(title)
        if L < 30:
            issues.append({"type": "title_short", "severity": "warning", "detail": f"Title çok kısa ({L} karakter). 50-60 önerilir."})
            deductions += 10
        elif L > 60:
            issues.append({"type": "title_long", "severity": "improvement", "detail": f"Title uzun ({L} karakter). 50-60 önerilir."})
            deductions += 5

    # Meta description (ideal 150-160)
    if not meta:
        issues.append({"type": "meta_missing", "severity": "warning", "detail": "Meta description eksik."})
        deductions += 15
    else:
        L = len(meta)
        if L < 120:
            issues.append({"type": "meta_short", "severity": "improvement", "detail": f"Meta description kısa ({L} karakter). 150-160 önerilir."})
            deductions += 5
        elif L > 160:
            issues.append({"type": "meta_long", "severity": "improvement", "detail": f"Meta description uzun ({L} karakter)."})
            deductions += 3

    # Thin content
    if word_count < 300:
        issues.append({"type": "thin_content", "severity": "warning", "detail": f"İnce içerik: {word_count} kelime. En az 300 önerilir."})
        deductions += 15
    elif word_count < 500:
        issues.append({"type": "thin_content", "severity": "improvement", "detail": f"İçerik kısa: {word_count} kelime."})
        deductions += 5

    # Internal link health
    if in_links == 0 and p.get("url") != p.get("final_url"):
        issues.append({"type": "no_internal_links", "severity": "improvement", "detail": "Bu sayfaya gelen internal link yok."})
        deductions += 5
    if out_links == 0:
        issues.append({"type": "no_outbound_links", "severity": "improvement", "detail": "Sayfadan çıkan internal link yok."})
        deductions += 3

    score = max(0, min(100, 100 - deductions))
    return PageScoreResult(url=p.get("url") or p.get("final_url") or "", score=score, issues=issues)


def analyze_crawl_pages(pages: list[dict]) -> list[PageScoreResult]:
    """Crawl sayfa listesi için skorlar."""
    return [score_page(p) for p in pages]
