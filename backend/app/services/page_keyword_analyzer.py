"""
URL + anahtar kelime listesi için sayfa içi kelime eşleşmesi ve SEO önerileri.

Kural tabanlı; harici API yok. crawl_single_page ile sayfa çekilir, kelimeler
title / meta / H1 / başlıklar / body snippet içinde aranır.
"""
from __future__ import annotations

from app.services.crawler import crawl_single_page


def _normalize(s: str) -> str:
    """Boşlukları tek space yap, strip, lowercase (Türkçe uyumlu arama için)."""
    if not s:
        return ""
    return " ".join(s.split()).lower().strip()


def _contains(text: str | None, keyword: str) -> bool:
    """Metinde anahtar kelime geçiyor mu (büyük/küçük harf duyarsız)."""
    if not text or not keyword:
        return False
    return _normalize(keyword) in _normalize(text)


async def analyze_page_keywords(url: str, keywords: list[str]) -> dict:
    """
    Verilen URL'yi tarar; her anahtar kelimenin title, meta, H1, başlıklar ve
    içerikte geçip geçmediğini raporlar; kural tabanlı SEO önerileri üretir.

    @param url Taranacak sayfa URL'i
    @param keywords Anahtar kelime listesi
    @return url, summary, per_keyword, recommendations
    """
    result: dict = {
        "url": url,
        "summary": {
            "total_keywords": len(keywords),
            "found_count": 0,
            "missing_count": 0,
            "by_placement": {
                "in_title": 0,
                "in_meta": 0,
                "in_h1": 0,
                "in_headings": 0,
                "in_body": 0,
            },
        },
        "per_keyword": [],
        "recommendations": [],
    }
    if not keywords:
        return result

    try:
        _, pages = await crawl_single_page(url)
        if not pages:
            result["recommendations"].append({
                "type": "error",
                "keywords": [],
                "message": "Sayfa alınamadı veya boş yanıt.",
            })
            return result
        pd = pages[0]
    except Exception as e:
        result["recommendations"].append({
            "type": "error",
            "keywords": [],
            "message": f"Sayfa taranırken hata: {e!s}",
        })
        return result

    title = pd.title or ""
    meta = pd.meta_description or ""
    h1 = pd.h1_h6[0] if pd.h1_h6 else ""
    headings_text = " ".join(pd.h1_h6) if pd.h1_h6 else ""
    body = pd.body_text_snippet or ""

    found_count = 0
    by_title: list[str] = []
    by_meta: list[str] = []
    by_h1: list[str] = []
    by_content: list[str] = []

    for kw in keywords:
        kw = kw.strip()
        if not kw:
            continue
        in_title = _contains(title, kw)
        in_meta = _contains(meta, kw)
        in_h1 = _contains(h1, kw)
        in_headings = _contains(headings_text, kw)
        in_body = _contains(body, kw)

        if in_title:
            result["summary"]["by_placement"]["in_title"] += 1
        if in_meta:
            result["summary"]["by_placement"]["in_meta"] += 1
        if in_h1:
            result["summary"]["by_placement"]["in_h1"] += 1
        if in_headings:
            result["summary"]["by_placement"]["in_headings"] += 1
        if in_body:
            result["summary"]["by_placement"]["in_body"] += 1

        any_found = in_title or in_meta or in_h1 or in_headings or in_body
        if any_found:
            found_count += 1
        else:
            by_content.append(kw)

        if not in_title:
            by_title.append(kw)
        if not in_meta:
            by_meta.append(kw)
        if not in_h1:
            by_h1.append(kw)

        if in_title and in_h1:
            status = "tam"
        elif any_found:
            status = "kısmi"
        else:
            status = "yok"

        result["per_keyword"].append({
            "keyword": kw,
            "in_title": in_title,
            "in_meta": in_meta,
            "in_h1": in_h1,
            "in_headings": in_headings,
            "in_body": in_body,
            "status": status,
        })

    result["summary"]["found_count"] = found_count
    result["summary"]["missing_count"] = len(keywords) - found_count

    if by_title:
        result["recommendations"].append({
            "type": "title",
            "keywords": by_title,
            "message": f"Şu kelimeler sayfa başlığında (title) yok: {', '.join(by_title)}. Title'a ekleyin.",
        })
    if by_meta:
        result["recommendations"].append({
            "type": "meta",
            "keywords": by_meta,
            "message": f"Şu kelimeler meta açıklamada yok: {', '.join(by_meta)}.",
        })
    if by_h1:
        result["recommendations"].append({
            "type": "h1",
            "keywords": by_h1,
            "message": f"Şu kelimeler H1'de yok: {', '.join(by_h1)}.",
        })
    if by_content:
        result["recommendations"].append({
            "type": "content",
            "keywords": by_content,
            "message": f"Şu kelimeler sayfada hiç geçmiyor: {', '.join(by_content)}. İçerik veya başlıklara ekleyin.",
        })

    return result
