"""
Kural tabanlı "Bu sayfa bu kelimede nasıl yükselir?" stratejisi.

Mevcut sayfa SEO verisi ile beslenir; harici API veya AI kullanılmaz.
"""


def build_keyword_page_strategy(
    keyword: str,
    ranking_url: str,
    page_seo_data: dict | None,
) -> dict:
    """
    Bu sayfa + bu kelime için kural tabanlı strateji üretir.

    @param keyword Anahtar kelime
    @param ranking_url Sıralanan sayfa URL
    @param page_seo_data title, meta_description, h1, word_count, internal_links_count, headings
    @return why_google_selected_this_page, content_optimization, keyword_placement,
            internal_link_plan, content_gap_analysis, quick_wins (boş olabilir)
    """
    if not page_seo_data:
        return {}

    title = (page_seo_data.get("title") or "").strip().lower()
    meta = (page_seo_data.get("meta_description") or "").strip().lower()
    h1 = (page_seo_data.get("h1") or "").strip().lower()
    word_count = page_seo_data.get("word_count") or 0
    internal_links_count = page_seo_data.get("internal_links_count") or 0
    headings = page_seo_data.get("headings") or []

    kw_lower = keyword.lower()

    why_parts: list[str] = []
    if kw_lower in ranking_url.lower():
        why_parts.append(f"URL anahtar kelime '{keyword}' içeriyor.")
    if kw_lower in title:
        why_parts.append(f"Sayfa başlığı anahtar kelimeyi içeriyor.")
    if kw_lower in h1:
        why_parts.append(f"H1 başlığı anahtar kelimeyi içeriyor.")
    if not why_parts:
        why_parts.append("Sayfa içeriği anahtar kelimeyle ilişkili görünüyor.")

    content_opt: list[str] = []
    if len(headings) < 3 and word_count > 500:
        content_opt.append("İçeriği H2/H3 alt başlıklarıyla yapılandırın.")
    if word_count < 800:
        content_opt.append("İçeriği genişletin; en az 800 kelime hedeflenebilir.")
    elif word_count < 1200:
        content_opt.append("İçerik derinliğini artırarak ilk 10 için güçlendirin.")

    keyword_place: list[str] = []
    if kw_lower not in title:
        keyword_place.append(f"Anahtar kelime '{keyword}' sayfa başlığında (title) yok.")
    if kw_lower not in h1:
        keyword_place.append(f"Anahtar kelime '{keyword}' H1 başlığında yok.")
    if meta and kw_lower not in meta:
        keyword_place.append(f"Anahtar kelime meta açıklamada veya ilk paragrafta kullanılmalı.")

    internal_plan: list[str] = []
    if internal_links_count < 3:
        internal_plan.append(
            f"Bu sayfaya gelen iç bağlantı az ({internal_links_count}). "
            "İlgili blog veya kategori sayfalarından bu sayfaya link verin."
        )
    else:
        internal_plan.append(
            "İç bağlantıları gözden geçirin; anahtar kelimeyle alakalı sayfalardan "
            "anchor metinlerle (örn. 'detaylı bilgi', 'buradan inceleyin') link verin."
        )

    gap: list[str] = []
    if word_count < 1000 and len(headings) < 5:
        gap.append("İçerik kapsamını artırın; alt konuları H2/H3 ile ele alın.")
    gap.append("Başlık sayısı ve kelime sayısıyla içerik derinliğini artırın.")

    quick: list[str] = []
    if kw_lower not in title:
        quick.append(f"Title'a anahtar kelime '{keyword}' ekleyin.")
    if kw_lower not in h1:
        quick.append(f"H1'e anahtar kelime '{keyword}' ekleyin.")
    if meta and kw_lower not in meta:
        quick.append("Meta açıklamada ve ilk paragrafta anahtar kelime kullanın.")
    if word_count < 800:
        quick.append("Sayfa kelime sayısını artırın.")
    if internal_links_count < 3:
        quick.append("İlgili sayfalardan bu sayfaya iç bağlantı ekleyin.")
    quick = list(dict.fromkeys(quick))[:5]

    return {
        "why_google_selected_this_page": " ".join(why_parts),
        "content_optimization": content_opt,
        "keyword_placement": keyword_place,
        "internal_link_plan": internal_plan,
        "content_gap_analysis": gap,
        "quick_wins": quick,
    }
