"""
Google Selection Score: kural tabanlı "Google bu sayfayı neden seçer?" skoru.

Harici API veya AI kullanılmaz; sadece mevcut sayfa verisi ve hedef kelime ile skor üretilir.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.services.crawler import PageData


def _normalize_page_data(page_data: "PageData | dict") -> dict:
    """
    PageData veya dict'i tek tip dict'e çevirir; eksik alanlar None/0 ile doldurulur.

    @param page_data PageData instance veya keyword_report'taki gibi dict
    @return title, meta_description, h1, headings, word_count, internal_links, url içeren dict
    """
    try:
        if hasattr(page_data, "url"):
            # PageData
            return {
                "url": getattr(page_data, "url", "") or "",
                "title": getattr(page_data, "title", None) or "",
                "meta_description": getattr(page_data, "meta_description", None) or "",
                "h1": (getattr(page_data, "h1_h6", None) or [""])[0] if getattr(page_data, "h1_h6", None) else "",
                "headings": list(getattr(page_data, "h1_h6", None) or []),
                "word_count": getattr(page_data, "word_count", None) or 0,
                "internal_links": getattr(page_data, "internal_links", None) or 0,
            }
        # dict
        h1_h6 = page_data.get("h1_h6") or page_data.get("headings") or []
        h1 = page_data.get("h1")
        if h1 is None and h1_h6:
            h1 = h1_h6[0] if isinstance(h1_h6[0], str) else ""
        return {
            "url": page_data.get("url") or "",
            "title": (page_data.get("title") or "").strip(),
            "meta_description": (page_data.get("meta_description") or "").strip(),
            "h1": (h1 or "").strip() if isinstance(h1, str) else "",
            "headings": list(h1_h6) if isinstance(h1_h6, list) else [],
            "word_count": page_data.get("word_count") or 0,
            "internal_links": page_data.get("internal_links") or page_data.get("internal_links_count") or 0,
        }
    except Exception:
        return {
            "url": "",
            "title": "",
            "meta_description": "",
            "h1": "",
            "headings": [],
            "word_count": 0,
            "internal_links": 0,
        }


def _keyword_in_url_slug(url: str, keyword: str) -> bool:
    """URL path'inde anahtar kelimenin slug hali var mı kontrol eder."""
    if not url or not keyword:
        return False
    slug = keyword.lower().strip().replace(" ", "-")
    path = url.split("?")[0].rstrip("/")
    return slug in path.lower()


def _score_intent_match(data: dict, kw_lower: str) -> int:
    """
    Niyet eşleşmesi skoru (0-20).
    keyword title'da +5, H1'de +5, ilk başlıklarda +5, URL slug'da +5.
    """
    score = 0
    if kw_lower in (data.get("title") or "").lower():
        score += 5
    if kw_lower in (data.get("h1") or "").lower():
        score += 5
    headings = data.get("headings") or []
    first_headings = " ".join((h for h in headings[:5] if isinstance(h, str))).lower()
    if kw_lower in first_headings:
        score += 5
    if _keyword_in_url_slug(data.get("url") or "", kw_lower):
        score += 5
    return min(20, score)


def _score_keyword_relevance(data: dict, kw_lower: str) -> int:
    """
    Anahtar kelime alaka skoru (0-20).
    title + H1 + headings'te varlığı yüksek; sadece body'de düşük.
    """
    in_title = kw_lower in (data.get("title") or "").lower()
    in_h1 = kw_lower in (data.get("h1") or "").lower()
    in_meta = kw_lower in (data.get("meta_description") or "").lower()
    headings = data.get("headings") or []
    in_headings = any(kw_lower in (str(h) or "").lower() for h in headings)
    if in_title and in_h1 and (in_meta or in_headings):
        return 20
    if in_title and (in_h1 or in_headings):
        return 16
    if in_title or in_h1:
        return 12
    if in_meta or in_headings:
        return 8
    return 4


def _score_content_depth(data: dict) -> int:
    """
    İçerik derinliği skoru (0-20).
    <300 kelime düşük, 300-800 orta, 800+ yüksek; 3'ten fazla heading bonus.
    """
    wc = data.get("word_count") or 0
    headings = data.get("headings") or []
    heading_count = len(headings)
    if wc >= 800:
        base = 16
    elif wc >= 300:
        base = 10
    else:
        base = 4
    bonus = 4 if heading_count > 3 else 0
    return min(20, base + bonus)


def _score_structure_quality(data: dict) -> int:
    """
    Yapı kalitesi skoru (0-20).
    Tek H1, başlık hiyerarşisi, paragraf ayrımı; tek blok metin düşük.
    """
    headings = data.get("headings") or []
    h_list = [h for h in headings if isinstance(h, str) and (h or "").strip()]
    single_h1 = 5 if len(h_list) >= 1 else 0
    hierarchy = 5 if len(h_list) >= 2 else 0
    wc = data.get("word_count") or 0
    has_content = 5 if wc >= 200 else 0
    no_gap = 5 if len(h_list) <= 15 else 0
    return min(20, single_h1 + hierarchy + has_content + no_gap)


def _score_internal_authority(data: dict) -> int:
    """
    İç otorite skoru (0-20).
    Sayfa içi internal link: 0 çok düşük, 1-3 orta, 4+ yüksek.
    """
    n = data.get("internal_links") or 0
    if n >= 4:
        return 20
    if n >= 1:
        return 12
    return 4


def _build_summary_and_lists(
    total: int,
    intent: int,
    relevance: int,
    depth: int,
    structure: int,
    authority: int,
    data: dict,
    kw_lower: str,
) -> tuple[str, list[str], list[str]]:
    """Skorlara göre Türkçe summary, strengths ve weaknesses üretir."""
    strengths: list[str] = []
    weaknesses: list[str] = []

    if total >= 85:
        summary = "Sayfa bu anahtar kelime için güçlü şekilde optimize; Google'ın bu sayfayı seçmesi muhtemel."
    elif total >= 70:
        summary = "Sayfa anahtar kelimeyle iyi uyumlu; güçlü aday. Küçük iyileştirmelerle daha da öne çıkabilir."
    elif total >= 40:
        summary = "Sayfa kısmen uyumlu. Title, H1 ve içerik derinliği güçlendirilirse sıralama şansı artar."
    else:
        summary = "Google bu sayfayı bu kelime için belirsiz görebilir. Niyet sinyalleri (title, H1, URL) ve içerik derinliği artırılmalı."

    if intent >= 15:
        strengths.append("Anahtar kelime title, H1 veya URL'de net; niyet eşleşmesi güçlü.")
    elif intent < 10:
        weaknesses.append("Anahtar kelime title, H1 veya URL'de yok veya zayıf; niyet sinyali düşük.")

    if relevance >= 14:
        strengths.append("Anahtar kelime başlık ve meta/başlıklarda iyi dağılmış.")
    elif relevance < 10:
        weaknesses.append("Anahtar kelime sayfa başlığı veya H1'de yok; alaka skoru düşük.")

    wc = data.get("word_count") or 0
    if wc >= 800:
        strengths.append("İçerik derinliği yeterli (800+ kelime).")
    elif wc >= 300:
        strengths.append("İçerik orta seviyede; 800+ kelime hedeflenebilir.")
    else:
        weaknesses.append("İçerik az (300 kelimeden az); derinlik artırılmalı.")

    headings = data.get("headings") or []
    if len(headings) >= 3:
        strengths.append("Başlık yapısı mevcut.")
    else:
        weaknesses.append("Daha fazla H2/H3 ile yapı güçlendirilebilir.")

    n_links = data.get("internal_links") or 0
    if n_links >= 4:
        strengths.append("Sayfa içi iç bağlantı sayısı iyi.")
    elif n_links == 0:
        weaknesses.append("Sayfada iç bağlantı yok; internal authority düşük.")

    return (summary, strengths, weaknesses)


def build_google_selection_score(page_data: "PageData | dict", keyword: str) -> dict:
    """
    Sayfa + anahtar kelime için kural tabanlı Google seçim skoru üretir.

    @param page_data PageData veya dict (title, meta_description, h1/headings, word_count, internal_links, url)
    @param keyword Hedef anahtar kelime
    @return selection_score, 5 kategori skoru, summary, strengths, weaknesses
    """
    try:
        data = _normalize_page_data(page_data)
    except Exception:
        data = _normalize_page_data({})

    kw = (keyword or "").strip()
    kw_lower = kw.lower() if kw else ""

    try:
        intent_match_score = _score_intent_match(data, kw_lower)
    except Exception:
        intent_match_score = 0

    try:
        keyword_relevance_score = _score_keyword_relevance(data, kw_lower)
    except Exception:
        keyword_relevance_score = 0

    try:
        content_depth_score = _score_content_depth(data)
    except Exception:
        content_depth_score = 0

    try:
        structure_quality_score = _score_structure_quality(data)
    except Exception:
        structure_quality_score = 0

    try:
        internal_authority_score = _score_internal_authority(data)
    except Exception:
        internal_authority_score = 0

    selection_score = min(
        100,
        intent_match_score
        + keyword_relevance_score
        + content_depth_score
        + structure_quality_score
        + internal_authority_score,
    )

    try:
        summary, strengths, weaknesses = _build_summary_and_lists(
            selection_score,
            intent_match_score,
            keyword_relevance_score,
            content_depth_score,
            structure_quality_score,
            internal_authority_score,
            data,
            kw_lower,
        )
    except Exception:
        summary = "Skor hesaplandı; özet üretilemedi."
        strengths = []
        weaknesses = []

    return {
        "selection_score": selection_score,
        "intent_match_score": intent_match_score,
        "keyword_relevance_score": keyword_relevance_score,
        "content_depth_score": content_depth_score,
        "structure_quality_score": structure_quality_score,
        "internal_authority_score": internal_authority_score,
        "summary": summary,
        "strengths": strengths,
        "weaknesses": weaknesses,
    }
