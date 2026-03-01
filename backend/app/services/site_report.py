"""
Site analizi raporu: eksiklikler ve öneriler.

Crawl çıktısından teknik SEO skoru, sayfa bazlı nokta atışı eksiklik listesi ve öneriler üretir.
"""
from urllib.parse import urlparse
from app.services.crawler import RobotsResult, PageData


def _path_from_url(url: str) -> str:
    """URL'den path (veya '/' anasayfa) döner."""
    p = urlparse(url)
    path = (p.path or "").rstrip("/") or "/"
    return path


def _issues_for_page(p: PageData, duplicate_title_urls: dict[str, list[str]]) -> tuple[list[str], list[str]]:
    """
    Tek bir sayfa için eksiklik ve öneri listesi.

    @param p Sayfa verisi
    @param duplicate_title_urls Aynı title'a sahip URL listesi (title -> [urls])
    @return (issues, recommendations)
    """
    issues: list[str] = []
    recs: list[str] = []
    path = _path_from_url(p.url)

    if not (p.title and p.title.strip()):
        issues.append("title eksik veya boş")
        recs.append("Bu sayfaya benzersiz bir <title> ekleyin (50-60 karakter, anahtar kelime içersin).")
    else:
        t = p.title.strip()
        if len(t) < 30:
            issues.append(f"title çok kısa ({len(t)} karakter, önerilen 50-60)")
            recs.append(f"Başlığı anahtar kelimelerle 50-60 karaktere çıkarın. Şu an: \"{t[:50]}{'...' if len(t) > 50 else ''}\"")
        if len(t) > 60:
            issues.append(f"title uzun ({len(t)} karakter, Google ~60 karakterde keser)")
            recs.append("Başlığı 60 karaktere indirgeyip anahtar kelimeyi başa alın.")
        if t in duplicate_title_urls and len(duplicate_title_urls[t]) > 1:
            issues.append("Bu title başka sayfalarda da kullanılıyor (çakışma)")
            recs.append("Bu sayfaya özgü, benzersiz bir title yazın.")

    if not (p.meta_description and p.meta_description.strip()):
        issues.append("meta description eksik")
        recs.append("Bu sayfaya meta description ekleyin (150-160 karakter), sayfa özeti ve anahtar kelime içersin.")
    else:
        md = (p.meta_description or "").strip()
        if len(md) < 120:
            issues.append(f"meta description kısa ({len(md)} karakter)")
            recs.append("Meta description'ı 150-160 karaktere çıkarın; anahtar kelime doğal geçsin.")
        if len(md) > 165:
            issues.append(f"meta description uzun ({len(md)} karakter)")
            recs.append("Meta description'ı 160 karaktere indirin.")

    if not (p.h1_h6 and len(p.h1_h6) > 0):
        issues.append("H1 başlık yok")
        recs.append("Sayfada tek bir H1 kullanın; ana konuyu ve anahtar kelimeyi H1'de geçirin.")

    wc = p.word_count or 0
    if wc < 300:
        issues.append(f"içerik az ({wc} kelime, önerilen en az 300)")
        recs.append("Bu sayfada en az 300 kelime içerik ekleyin; anahtar kelimeleri doğal kullanın.")

    if p.noindex:
        issues.append("noindex etiketi var (sayfa indexlenmeyebilir)")
        recs.append("Sadece giriş/teşekkür sayfalarında noindex kullanın; içerik sayfalarında kaldırın.")

    return (issues, recs)


def build_site_report(
    site_url: str,
    robots: RobotsResult,
    pages: list[PageData],
    single_page_mode: bool = False,
) -> dict:
    """
    Site analizi raporu JSON'u oluşturur.
    single_page_mode=True ise sadece verilen tek sayfa için eksiklik/öneri üretilir (robots/sitemap atlanır).

    @param site_url Hedef site URL (veya tek sayfa URL)
    @param robots robots.txt sonucu (single_page_mode'da kullanılmaz)
    @param pages Crawl edilen sayfalar (tek sayfa veya çoklu)
    @param single_page_mode True ise yalnızca bu sayfa için çözüm sunulur
    @return Rapor dict (summary, pages_with_issues, issues, recommendations, ...)
    """
    issues: list[str] = []
    recommendations: list[str] = []

    if not single_page_mode:
        if robots.status_code != 200:
            issues.append("robots.txt bulunamadı veya 200 dönmüyor.")
            recommendations.append("robots.txt dosyası ekleyin ve 200 OK döndüğünden emin olun.")
        elif not robots.sitemap_urls:
            issues.append("robots.txt içinde Sitemap bildirimi yok.")
            recommendations.append("robots.txt içine Sitemap: ... satırı ekleyin.")
        else:
            recommendations.append("Sitemap'i Google Search Console'a gönderin.")

    duplicate_titles: dict[str, list[str]] = {}
    for p in pages:
        if p.title:
            t = p.title.strip()
            duplicate_titles.setdefault(t, []).append(p.url)
    dupes = {t: urls for t, urls in duplicate_titles.items() if len(urls) > 1}

    if not single_page_mode:
        pages_without_title = [p for p in pages if not (p.title and p.title.strip())]
        if pages_without_title:
            issues.append(f"{len(pages_without_title)} sayfada <title> eksik veya boş.")
            recommendations.append("Tüm sayfalara benzersiz ve açıklayıcı title ekleyin (50-60 karakter önerilir).")

        pages_without_meta = [p for p in pages if not (p.meta_description and p.meta_description.strip())]
        if pages_without_meta:
            issues.append(f"{len(pages_without_meta)} sayfada meta description eksik.")
            recommendations.append("Her sayfaya meta description ekleyin (150-160 karakter).")

        if dupes:
            issues.append(f"Çoğaltılmış title kullanılan sayfalar var ({len(dupes)} farklı title, birden fazla URL).")
            recommendations.append("Her sayfa için benzersiz title yazın.")

        noindex_pages = [p for p in pages if p.noindex]
        if noindex_pages and len(noindex_pages) == len(pages):
            issues.append("Tüm sayfalar noindex; site indexlenmeyebilir.")
        elif noindex_pages:
            recommendations.append("noindex kullanımını sadece giriş/teşekkür sayfalarıyla sınırlayın.")

    # Sayfa bazlı: her sayfa için eksiklik ve nokta atışı öneri
    pages_with_issues: list[dict] = []
    for p in pages:
        page_issues, page_recs = _issues_for_page(p, dupes)
        path = _path_from_url(p.url)
        if not page_issues and single_page_mode:
            # Tek sayfa modunda eksiklik yoksa da rapora ekle (olumlu geri bildirim)
            pages_with_issues.append({
                "url": p.url,
                "path": path,
                "title": (p.title or "").strip() or None,
                "meta_description": (p.meta_description or "").strip()[:160] or None,
                "word_count": p.word_count,
                "issues": [],
                "recommendations": ["Bu sayfada tespit edilen eksiklik yok. Title, meta description ve H1 kullanımı uygunsa arama sonuçlarında iyi görünecektir."],
            })
        elif page_issues:
            pages_with_issues.append({
                "url": p.url,
                "path": path,
                "title": (p.title or "").strip() or None,
                "meta_description": (p.meta_description or "").strip()[:160] or None,
                "word_count": p.word_count,
                "issues": page_issues,
                "recommendations": page_recs,
            })

    # Özet skor
    if single_page_mode:
        score = 100
        if pages_with_issues:
            p0 = pages_with_issues[0]
            score -= min(60, len(p0["issues"]) * 15)
        score = max(0, score)
    else:
        pages_without_title = [p for p in pages if not (p.title and p.title.strip())]
        pages_without_meta = [p for p in pages if not (p.meta_description and p.meta_description.strip())]
        score = 100
        score -= 15 if robots.status_code != 200 else 0
        score -= 10 if not robots.sitemap_urls else 0
        score -= min(20, len(pages_without_title) * 5)
        score -= min(15, len(pages_without_meta) * 3)
        score -= min(15, len(dupes) * 5)
        score = max(0, score)

    return {
        "single_page_mode": single_page_mode,
        "summary": {
            "score": score,
            "issues_count": len(issues),
            "pages_crawled": len(pages),
            "pages_with_issues_count": len(pages_with_issues),
        },
        "robots": None if single_page_mode else {
            "status": robots.status_code,
            "has_sitemap": len(robots.sitemap_urls) > 0,
            "sitemap_count": len(robots.sitemap_urls),
        },
        "sitemap": None if single_page_mode else {"url_count": len(pages)},
        "pages": [
            {
                "url": p.url,
                "path": _path_from_url(p.url),
                "title": p.title,
                "meta_description": (p.meta_description[:200] + "...") if p.meta_description and len(p.meta_description) > 200 else p.meta_description,
                "status_code": p.status_code,
                "word_count": p.word_count,
                "noindex": p.noindex,
            }
            for p in pages
        ],
        "pages_with_issues": pages_with_issues,
        "issues": issues,
        "recommendations": recommendations,
    }
