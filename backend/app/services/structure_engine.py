"""
Site structure engine (MODULE D): iç link grafı, orphan/weak/hub sayfalar, depth dağılımı.
Crawl verisi üzerinden hesaplanır; harici istek yok.
"""


def analyze_structure(
    pages: list[dict],
    sitemap_urls: list[str] | None = None,
) -> dict:
    """
    Crawl sayfa listesinden yapı analizi.

    @param pages [{"url", "final_url", "in_link_count", "out_link_count", "depth", "from_sitemap"}, ...]
    @param sitemap_urls Sitemap'teki URL'ler (orphan hesabı için)
    @return summary, orphans, weak_pages, hub_pages, depth_distribution, recommendations
    """
    crawled = {p.get("url"): p for p in pages}
    crawled.update((p.get("final_url"), p) for p in pages if p.get("final_url"))
    sitemap_set = set(sitemap_urls or [])
    orphans = [u for u in sitemap_set if u not in crawled]

    weak = [p for p in pages if (p.get("in_link_count") or 0) < 2 and (p.get("out_link_count") or 0) < 2]
    hub = [p for p in pages if (p.get("in_link_count") or 0) >= 10]
    depth_counts: dict[int, int] = {}
    for p in pages:
        d = p.get("depth") or 0
        depth_counts[d] = depth_counts.get(d, 0) + 1
    depth_distribution = [{"depth": k, "count": v} for k, v in sorted(depth_counts.items())]

    recommendations: list[str] = []
    for p in weak[:20]:
        url = p.get("url") or p.get("final_url") or ""
        in_c = p.get("in_link_count") or 0
        if in_c <= 1:
            recommendations.append(f"'{url}' sadece {in_c} internal link alıyor; internal link artırılması önerilir.")
    for p in hub[:5]:
        url = p.get("url") or p.get("final_url") or ""
        recommendations.append(f"Hub sayfa: '{url}' — {p.get('in_link_count')} gelen link.")

    return {
        "total_pages": len(pages),
        "orphan_count": len(orphans),
        "orphan_urls": orphans[:100],
        "weak_pages_count": len(weak),
        "weak_pages": [{"url": p.get("url") or p.get("final_url"), "in_links": p.get("in_link_count"), "out_links": p.get("out_link_count")} for p in weak[:50]],
        "hub_pages_count": len(hub),
        "hub_pages": [{"url": p.get("url") or p.get("final_url"), "in_links": p.get("in_link_count")} for p in hub[:20]],
        "depth_distribution": depth_distribution,
        "recommendations": recommendations[:30],
    }
