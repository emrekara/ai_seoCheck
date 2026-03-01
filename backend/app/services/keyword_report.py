"""
Anahtar kelime raporu: SERP'te sıra + sayfa bazlı nokta atışı yapılacaklar.

Örn. "Bu kelimede şu an /tr/ketojenik-diyet/ sıralanıyor; anasayfa yerine alt sayfa çıkıyor" ve anasayfayı öne çıkarmak için somut adımlar.
"""
from urllib.parse import urlparse
from app.services.url_utils import normalize_domain, normalize_root_url
from app.services.serp import fetch_serp_top_100, find_domain_in_serp
from app.services.crawler import crawl_single_page
from app.services.keyword_page_strategy import build_keyword_page_strategy
from app.services.google_selection_score import build_google_selection_score


def _path_or_home(url: str, root_url: str) -> str:
    """URL'nin path'ini döner; anasayfa ise '/'."""
    parsed = urlparse(url)
    path = (parsed.path or "").rstrip("/") or "/"
    return path


def _is_homepage(url: str, root_url: str) -> bool:
    """URL anasayfa mı (path / veya boş)."""
    path = _path_or_home(url, root_url)
    return path == "/" or path == ""


async def build_keyword_report(site_url: str, keywords: list[str]) -> dict:
    """
    Her anahtar kelime için SERP çeker, hedef domain'i bulur.
    Hangi sayfanın sıralandığını açık yazar; anasayfa yerine alt sayfa çıkıyorsa nokta atışı öneri verir.

    @param site_url Hedef site URL
    @param keywords Anahtar kelime listesi
    @return by_keyword: positions, matches, ranking_page_summary, done, todo (sayfa bazlı)
    """
    domain = normalize_domain(site_url)
    root_url = normalize_root_url(site_url)
    result: dict = {"by_keyword": {}}

    for kw in keywords:
        page_strategy_result: dict = {}
        google_selection: dict = {}
        entries = await fetch_serp_top_100(kw)
        if not entries:
            result["by_keyword"][kw] = {
                "positions": [],
                "in_top_100": False,
                "matches": [],
                "ranking_page_summary": None,
                "done": ["SERP API yapılandırılmamış veya veri alınamadı. SERP_API_KEY ortam değişkenini ayarlayın (örn. SerpApi)."],
                "todo": ["SERP API anahtarı ekledikten sonra tekrar analiz edin."],
                "competitors_preview": [],
                "page_strategy": {},
                "google_selection": {},
            }
            continue

        matches = find_domain_in_serp(entries, domain)
        positions = [m.position for m in matches]
        in_top_100 = len(matches) > 0
        done: list[str] = []
        todo: list[str] = []
        ranking_page_summary: dict | None = None

        if in_top_100:
            best = min(positions)
            best_match = next(m for m in matches if m.position == best)
            best_url = best_match.url
            best_path = _path_or_home(best_url, root_url)
            is_home = _is_homepage(best_url, root_url)

            ranking_page_summary = {
                "url": best_url,
                "path": best_path,
                "title": best_match.title,
                "snippet": (best_match.snippet or "")[:200],
                "position": best,
                "is_homepage": is_home,
            }

            done.append(f"'{kw}' kelimesinde ilk 100'desiniz (en iyi sıra: {best}).")
            done.append(f"Bu kelimede sıralanan sayfa: {best_path} — \"{best_match.title or 'Başlık yok'}\"")
            for m in matches:
                done.append(f"Sıra {m.position}: {m.url} — {m.title or 'Başlık yok'}")

            if not is_home:
                todo.append(f"Bu kelimede şu an anasayfa değil, alt sayfa sıralanıyor: {best_path}. Anasayfayı \"{kw}\" için öne çıkarmak istiyorsanız:")
                todo.append(f"  → Anasayfada <title> içinde \"{kw}\" geçirin (örn. \"{kw} | Siteniz\").")
                todo.append(f"  → Anasayfada meta description'da \"{kw}\" doğal bir cümlede kullanın.")
                todo.append(f"  → Anasayfada H1 veya ana başlıkta \"{kw}\" kullanın; kısa bir giriş paragrafında da geçirin.")
                todo.append(f"  → Mevcut sıralanan sayfayı ({best_path}) korumak istiyorsanız bu sayfadaki title/meta/H1'i güçlendirerek ilk 10'a taşıyabilirsiniz.")
            else:
                todo.append(f"Bu kelimede anasayfa sıralanıyor; iyi. İlk 10'a taşımak için title ve meta description'da \"{kw}\" kullanımını güçlendirin.")

            if best > 10:
                todo.append("İlk 10'a çıkmak için sıralanan sayfada içerik derinliğini artırın; title ve meta description anahtar kelime odaklı olsun.")
            if best > 3:
                todo.append("Üst sıralardaki rakiplerin title uzunluklarını inceleyin; benzer uzunlukta ve anahtar kelime odaklı başlık yazın.")

            # Sıralanan sayfa (kendi sitemiz) için kural tabanlı strateji; tek yerel fetch
            try:
                _, pages = await crawl_single_page(best_url)
                if pages:
                    pd = pages[0]
                    page_seo_dict = {
                        "title": pd.title or "",
                        "meta_description": pd.meta_description or "",
                        "h1": pd.h1_h6[0] if pd.h1_h6 else "",
                        "word_count": pd.word_count or 0,
                        "internal_links_count": pd.internal_links or 0,
                        "headings": list(pd.h1_h6) if pd.h1_h6 else [],
                    }
                    page_strategy_result = build_keyword_page_strategy(
                        keyword=kw,
                        ranking_url=best_url,
                        page_seo_data=page_seo_dict,
                    )
                    try:
                        google_selection = build_google_selection_score(page_data=pd, keyword=kw)
                    except Exception:
                        google_selection = {}
            except Exception:
                page_strategy_result = {}
                google_selection = {}
        else:
            done.append(f"'{kw}' kelimesinde şu an ilk 100'de görünmüyorsunuz.")
            todo.append(f"\"{kw}\" için hedef sayfada (tercihen anasayfa veya ilgili kategori): <title> içinde bu kelimeyi kullanın.")
            todo.append(f"Meta description'a \"{kw}\" doğal bir cümlede ekleyin (150-160 karakter).")
            todo.append(f"H1'de \"{kw}\" geçirin; sayfada en az 300 kelime içerik ve anahtar kelime kullanımı olsun.")
            todo.append("Bu kelimeyi hedefleyen bir sayfa yoksa ilgili bir sayfa oluşturun veya mevcut sayfada içerik ekleyin.")

        competitors_preview = [
            {"position": e.position, "domain": e.domain, "title": e.title}
            for e in entries[:10]
        ]
        kw_payload: dict = {
            "positions": positions,
            "in_top_100": in_top_100,
            "matches": [
                {"position": m.position, "url": m.url, "path": _path_or_home(m.url, root_url), "title": m.title, "snippet": m.snippet}
                for m in matches
            ],
            "ranking_page_summary": ranking_page_summary,
            "done": done,
            "todo": todo,
            "competitors_preview": competitors_preview,
        }
        kw_payload["page_strategy"] = page_strategy_result
        kw_payload["google_selection"] = google_selection
        result["by_keyword"][kw] = kw_payload
    return result
