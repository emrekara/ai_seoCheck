"""
URL + anahtar kelime listesi için sayfa içi kelime eşleşmesi ve SEO önerileri.

Kural tabanlı; harici API yok. crawl_single_page ile sayfa çekilir, kelimeler
title / meta / H1 / başlıklar / body snippet içinde aranır.
Kelimenin geçtiği bölümün anlamlılığı (keyword stuffing, bağlam uzunluğu) kural tabanlı değerlendirilir.
"""
from __future__ import annotations

import re

from app.services.crawler import crawl_single_page
from app.services.semantic_meaningfulness import semantic_similarity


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


def _extract_snippet(text: str, keyword: str, max_before: int = 50, max_after: int = 50) -> str:
    """
    Anahtar kelimenin geçtiği bölümü (bağlam) döndürür.

    @param text Kaynak metin
    @param keyword Aranan kelime (veya kelime grubu)
    @param max_before Kelimeden önce max karakter
    @param max_after Kelimeden sonra max karakter
    @return Kırpılmış snippet; baş/son kesilmişse ... eklenir
    """
    if not text or not keyword:
        return ""
    text_norm = _normalize(text)
    kw_norm = _normalize(keyword)
    pos = text_norm.find(kw_norm)
    if pos < 0:
        return ""
    start = max(0, pos - max_before)
    end = min(len(text_norm), pos + len(kw_norm) + max_after)
    snippet = text_norm[start:end].strip()
    if start > 0:
        snippet = "…" + snippet
    if end < len(text_norm):
        snippet = snippet + "…"
    return snippet


def _count_occurrences(text: str, keyword: str) -> int:
    """Metinde anahtar kelimenin (büyük/küçük harf duyarsız) kaç kez geçtiğini döndürür."""
    if not text or not keyword:
        return 0
    text_norm = _normalize(text)
    kw_norm = _normalize(keyword)
    return len(re.findall(re.escape(kw_norm), text_norm))


def _meaningfulness(placement: str, snippet: str, keyword: str, full_text: str) -> dict:
    """
    Kelimenin geçtiği bölümün anlamlılığını kural tabanlı değerlendirir.

    Keyword stuffing, çok kısa bağlam ve doğal cümle uzunluğu dikkate alınır.
    Harici kütüphane kullanılmaz.

    @param placement "title" | "meta" | "h1" | "headings" | "body"
    @param snippet Kelimenin geçtiği kırpılmış metin
    @param keyword Anahtar kelime
    @param full_text İlgili alanın tam metni
    @return {"level": "yüksek"|"orta"|"düşük", "reason": "..."}
    """
    level = "yüksek"
    reason = "Kelime doğal bir bağlamda kullanılmış."
    word_count = len(full_text.split()) if full_text else 0
    occurrences = _count_occurrences(full_text, keyword)

    if placement == "title":
        if occurrences >= 2:
            level = "düşük"
            reason = "Anahtar kelime title içinde birden fazla geçiyor (keyword stuffing riski)."
        elif word_count < 3:
            level = "düşük"
            reason = "Title çok kısa; kelime tek başına veya çok dar bağlamda."
        elif word_count < 6:
            level = "orta"
            reason = "Title kısa; bağlam sınırlı ama kullanım kabul edilebilir."
        else:
            kw_pos = _normalize(full_text).find(_normalize(keyword))
            if kw_pos >= 0 and kw_pos < 40:
                reason = "Kelime title’ın başında; niyet sinyali güçlü."
            else:
                reason = "Kelime title’da doğal bir ifade içinde."

    elif placement == "meta":
        if occurrences >= 2:
            level = "düşük"
            reason = "Anahtar kelime meta açıklamada birden fazla geçiyor (tekrar riski)."
        elif word_count < 5:
            level = "düşük"
            reason = "Meta açıklama çok kısa; bağlam zayıf."
        elif word_count < 15:
            level = "orta"
            reason = "Meta kısa; kelime var ama cümle derinliği sınırlı."
        else:
            reason = "Meta açıklamada kelime anlamlı bir cümle içinde."

    elif placement in ("h1", "headings"):
        if occurrences >= 2:
            level = "düşük"
            reason = "Başlıkta anahtar kelime tekrarlanıyor."
        elif word_count < 2:
            level = "orta"
            reason = "Başlık kısa; kelime tek başına veya çok kısa ifade."
        else:
            reason = "Başlıkta kelime anlamlı bir ifade içinde."

    elif placement == "body":
        snippet_word_count = len(snippet.split()) if snippet else 0
        if occurrences >= 5 and word_count < 200:
            level = "düşük"
            reason = "İçerikte kelime çok sık geçiyor; keyword stuffing riski."
        elif occurrences >= 3 and word_count < 100:
            level = "orta"
            reason = "Kısa metinde kelime birkaç kez geçiyor; dozaj takip edilmeli."
        elif snippet_word_count < 5:
            level = "orta"
            reason = "Kelimenin geçtiği bağlam kısa; çevre cümle genişletilebilir."
        else:
            reason = "İçerikte kelime yeterli bağlam içinde kullanılmış."

    return {"level": level, "reason": reason}


def _rule_level_to_score(level: str) -> float:
    """Kural tabanlı level -> sayısal skor (yüksek=1.0, orta=0.5, düşük=0.0)."""
    if level == "yüksek":
        return 1.0
    if level == "orta":
        return 0.5
    return 0.0


def _final_score_to_level(score: float) -> str:
    """final_score -> final_level (yüksek | orta | düşük)."""
    if score > 0.75:
        return "yüksek"
    if score >= 0.55:
        return "orta"
    return "düşük"


# Placement'lar tutarlılık için (meta hariç). Label'lar reason üretimi için.
_CONSISTENCY_PLACEMENTS = ("title", "h1", "headings", "body")
_PLACEMENT_LABELS = {"title": "Title", "h1": "H1", "headings": "Başlıklar", "body": "İçerik"}


def _compute_semantic_consistency(contexts: dict) -> dict | None:
    """
    Title, h1, headings, body için geçerli semantic_score'lardan spread ve tutarlılık seviyesi hesaplar.
    semantic_skipped==True veya semantic_score eksik/None olan placement'lar dahil edilmez.
    En az 2 geçerli skor yoksa None döner (alan eklenmez).
    """
    valid: list[tuple[str, float]] = []
    for key in _CONSISTENCY_PLACEMENTS:
        info = contexts.get(key)
        if not info or not isinstance(info, dict):
            continue
        m = info.get("meaningful")
        if not m or not isinstance(m, dict):
            continue
        if m.get("semantic_skipped") is True:
            continue
        score = m.get("semantic_score")
        if score is None:
            continue
        try:
            valid.append((key, float(score)))
        except (TypeError, ValueError):
            continue
    if len(valid) < 2:
        return None
    scores = [s for _, s in valid]
    spread = max(scores) - min(scores)
    if spread <= 0.15:
        consistency_level = "high"
    elif spread <= 0.30:
        consistency_level = "medium"
    else:
        consistency_level = "low"
    min_idx = min(range(len(valid)), key=lambda i: valid[i][1])
    max_idx = max(range(len(valid)), key=lambda i: valid[i][1])
    min_section = _PLACEMENT_LABELS.get(valid[min_idx][0], valid[min_idx][0])
    max_section = _PLACEMENT_LABELS.get(valid[max_idx][0], valid[max_idx][0])
    reason = f"{max_section} semantic güçlü ama {min_section} semantik olarak zayıf."
    return {
        "consistency_level": consistency_level,
        "spread": round(spread, 4),
        "reason": reason,
    }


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
    keyword_embedding_cache: dict[str, list[float]] = {}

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

        contexts: dict = {}
        if in_title:
            snippet_title = _extract_snippet(title, kw, 40, 40)
            rule_title = _meaningfulness("title", snippet_title, kw, title)
            sem_title = semantic_similarity(kw, snippet_title, keyword_embedding_cache)
            rule_score_t = _rule_level_to_score(rule_title["level"])
            final_score_t = 0.7 * sem_title["semantic_score"] + 0.3 * rule_score_t
            meaningful_title = {
                "rule_level": rule_title["level"],
                "semantic_level": sem_title["semantic_level"],
                "final_level": _final_score_to_level(final_score_t),
                "reason": rule_title["reason"],
                "rule_score": rule_score_t,
                "semantic_score": sem_title["semantic_score"],
                "final_score": round(final_score_t, 4),
            }
            contexts["title"] = {"snippet": snippet_title, "meaningful": meaningful_title}
        if in_meta:
            snippet_meta = _extract_snippet(meta, kw, 60, 60)
            rule_meta = _meaningfulness("meta", snippet_meta, kw, meta)
            sem_meta = semantic_similarity(kw, snippet_meta, keyword_embedding_cache)
            rule_score_m = _rule_level_to_score(rule_meta["level"])
            final_score_m = 0.7 * sem_meta["semantic_score"] + 0.3 * rule_score_m
            meaningful_meta = {
                "rule_level": rule_meta["level"],
                "semantic_level": sem_meta["semantic_level"],
                "final_level": _final_score_to_level(final_score_m),
                "reason": rule_meta["reason"],
                "rule_score": rule_score_m,
                "semantic_score": sem_meta["semantic_score"],
                "final_score": round(final_score_m, 4),
            }
            contexts["meta"] = {"snippet": snippet_meta, "meaningful": meaningful_meta}
        if in_h1:
            snippet_h1 = _extract_snippet(h1, kw, 40, 40)
            rule_h1 = _meaningfulness("h1", snippet_h1, kw, h1)
            sem_h1 = semantic_similarity(kw, snippet_h1, keyword_embedding_cache)
            rule_score_h = _rule_level_to_score(rule_h1["level"])
            final_score_h = 0.7 * sem_h1["semantic_score"] + 0.3 * rule_score_h
            meaningful_h1 = {
                "rule_level": rule_h1["level"],
                "semantic_level": sem_h1["semantic_level"],
                "final_level": _final_score_to_level(final_score_h),
                "reason": rule_h1["reason"],
                "rule_score": rule_score_h,
                "semantic_score": sem_h1["semantic_score"],
                "final_score": round(final_score_h, 4),
            }
            contexts["h1"] = {"snippet": snippet_h1, "meaningful": meaningful_h1}
        if in_headings:
            snippet_headings = _extract_snippet(headings_text, kw, 50, 50)
            rule_headings = _meaningfulness("headings", snippet_headings, kw, headings_text)
            sem_headings = semantic_similarity(kw, snippet_headings, keyword_embedding_cache)
            rule_score_hd = _rule_level_to_score(rule_headings["level"])
            final_score_hd = 0.7 * sem_headings["semantic_score"] + 0.3 * rule_score_hd
            meaningful_headings = {
                "rule_level": rule_headings["level"],
                "semantic_level": sem_headings["semantic_level"],
                "final_level": _final_score_to_level(final_score_hd),
                "reason": rule_headings["reason"],
                "rule_score": rule_score_hd,
                "semantic_score": sem_headings["semantic_score"],
                "final_score": round(final_score_hd, 4),
            }
            contexts["headings"] = {"snippet": snippet_headings, "meaningful": meaningful_headings}
        if in_body:
            snippet_body = _extract_snippet(body, kw, 80, 80)
            rule_body = _meaningfulness("body", snippet_body, kw, body)
            sem_body = semantic_similarity(kw, snippet_body, keyword_embedding_cache)
            rule_score_b = _rule_level_to_score(rule_body["level"])
            final_score_b = 0.7 * sem_body["semantic_score"] + 0.3 * rule_score_b
            meaningful_body = {
                "rule_level": rule_body["level"],
                "semantic_level": sem_body["semantic_level"],
                "final_level": _final_score_to_level(final_score_b),
                "reason": rule_body["reason"],
                "rule_score": rule_score_b,
                "semantic_score": sem_body["semantic_score"],
                "final_score": round(final_score_b, 4),
            }
            contexts["body"] = {"snippet": snippet_body, "meaningful": meaningful_body}

        payload: dict = {
            "keyword": kw,
            "in_title": in_title,
            "in_meta": in_meta,
            "in_h1": in_h1,
            "in_headings": in_headings,
            "in_body": in_body,
            "status": status,
            "contexts": contexts,
        }
        consistency = _compute_semantic_consistency(contexts)
        if consistency is not None:
            payload["semantic_consistency"] = consistency
        result["per_keyword"].append(payload)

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

    for item in result["per_keyword"]:
        ctx = item.get("contexts") or {}
        kw = item.get("keyword", "")
        for placement_key, placement_label in (
            ("title", "Title"),
            ("meta", "Meta açıklama"),
            ("h1", "H1"),
            ("headings", "Başlıklar"),
            ("body", "İçerik"),
        ):
            info = ctx.get(placement_key)
            if info and isinstance(info, dict):
                m = info.get("meaningful") or {}
                final_level = m.get("final_level")
                rule_level = m.get("rule_level")
                semantic_level = m.get("semantic_level")
                reason = m.get("reason", "")
                add_rec = False
                if final_level == "düşük":
                    add_rec = True
                elif rule_level == "düşük" and semantic_level != "high":
                    add_rec = True
                if add_rec and reason:
                    result["recommendations"].append({
                        "type": "meaningfulness",
                        "keywords": [kw],
                        "message": f"'{kw}' — {placement_label}: {reason}",
                    })

    return result
