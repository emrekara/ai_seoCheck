"""
Template grouping (MODULE F): URL pattern tespiti, şablon başına ortalama skor ve yaygın sorunlar.
"""
import re
from collections import defaultdict
from urllib.parse import urlparse


def _path_pattern(path: str) -> str:
    """Path'ten şablon çıkar: /blog/123 -> blog, /urun/xyz -> urun, / -> homepage."""
    if not path or path == "/":
        return "homepage"
    parts = [p for p in path.split("/") if p and not re.match(r"^[\d-]+$", p)]
    if not parts:
        return "homepage"
    return "/" + parts[0] + "/*"


def group_pages_by_template(
    pages: list[dict],
    page_scores: dict[str, int] | None = None,
    page_issues: dict[str, list[dict]] | None = None,
) -> list[dict]:
    """
    Sayfaları URL şablonuna göre gruplar.
    @param pages [{"url", "final_url", ...}, ...]
    @param page_scores url -> score (0-100), opsiyonel
    @param page_issues url -> [{"type", "severity", "detail"}], opsiyonel
    @return [{"pattern", "name", "page_count", "avg_score", "common_issues", "urls"}, ...]
    """
    by_pattern: dict[str, list[dict]] = defaultdict(list)
    for p in pages:
        url = p.get("final_url") or p.get("url") or ""
        parsed = urlparse(url if "://" in url else f"https://{url}")
        path = parsed.path or "/"
        pattern = _path_pattern(path)
        name = pattern.strip("/").replace("/*", "") or "homepage"
        by_pattern[pattern].append({**p, "_pattern": pattern, "_name": name})

    result = []
    for pattern, group in sorted(by_pattern.items(), key=lambda x: -len(x[1])):
        urls = [p.get("url") or p.get("final_url") for p in group]
        scores = [page_scores.get(u) for u in urls if page_scores and page_scores.get(u) is not None]
        avg_score = round(sum(scores) / len(scores), 1) if scores else None
        all_issues: list[str] = []
        if page_issues:
            for u in urls:
                for iss in page_issues.get(u) or []:
                    all_issues.append(iss.get("detail") or iss.get("type") or "")
        from collections import Counter
        common = [t for t, _ in Counter(all_issues).most_common(5) if t]
        result.append({
            "pattern": pattern,
            "name": group[0]["_name"] if group else pattern,
            "page_count": len(group),
            "avg_score": avg_score,
            "common_issues": common[:5],
            "urls": urls[:20],
        })
    return result
