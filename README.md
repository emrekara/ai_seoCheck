# SEO Analiz ve Gelişmiş Site Tarama

Bu uygulama, web sitelerinin **SEO altyapısını** yerel crawler ve kural tabanlı analizle inceler. **Sıfır maliyet** mimari: ücretli SERP/AI/LLM API’leri kullanılmaz; tüm analiz kendi crawler ve motorlarıyla yapılır.

---

## Mimari: Sıfır maliyet

- **Harici ücretli servis yok:** SERP sağlayıcı, OpenAI veya diğer ücretli SEO/AI API’leri kullanılmaz.
- **Tamamen yerel:** Sitemap + BFS crawl, indexability, technical SEO skoru, site yapısı, değişiklik takibi ve şablon gruplama kendi mantığımızla çalışır.
- **Mevcut özellikler:** Tek sayfa analizi ve (isteğe bağlı) anahtar kelime/SERP analizi mevcut kodda durur; yeni modüller buna bağımlı değildir.

---

## Yeni modüller (yerel, ücretsiz)

| Modül | Açıklama |
|-------|----------|
| **Crawl** | Sitemap + BFS ile site tarama; kırık link, yönlendirme zinciri, orphan, derinlik, in/out link. |
| **Indexability** | Canonical, noindex/nofollow, duplicate title/H1, near-duplicate (kural tabanlı). |
| **Technical SEO** | Sayfa skoru 0–100; title/meta/içerik/link kuralları (critical/warning/improvement). |
| **Site yapısı** | İç link grafı; orphan, zayıf ve hub sayfalar; derinlik dağılımı; öneriler. |
| **Değişiklik takibi** | Crawl sonrası snapshot; aynı URL için önceki snapshot ile diff (title, kelime sayısı, canonical vb.). |
| **Şablon analizi** | URL pattern’e göre gruplama (/blog/*, /urun/* vb.); şablon başına ortalama skor ve yaygın sorunlar. |

---

## Teknik özet

| Bileşen | Açıklama |
|---------|----------|
| **Backend** | Python 3.11+, FastAPI; Celery + Redis kuyruk. |
| **Veritabanı** | SQLite (geliştirme) veya PostgreSQL; job, crawl, issues, snapshots. |
| **Frontend** | React, Vite, TypeScript. |
| **Dış servisler** | Sadece hedef sitelere HTTP (crawl). SERP/PageSpeed mevcut kodda isteğe bağlı. |

---

## Gereksinimler

- Python 3.11+
- Node 18+ (frontend)
- Redis (Celery kuyruk)

---

## Yerel çalıştırma

### Tek komutla başlatma (Windows)

Backend ve frontend'i aynı anda başlatmak için proje kökünde:

```bat
run.bat
```

İki ayrı terminal penceresi açılır (Backend: 8000, Frontend: 5173). İlk kez çalıştırmadan önce backend'de `python -m venv .venv`, `pip install -r requirements.txt` ve frontend'de `npm install` yapılmış olmalı.

---

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
# Redis çalışıyor olmalı
set REDIS_URL=redis://localhost:6379/0
uvicorn app.main:app --reload --port 8000
```

### Worker (ayrı terminal)

**Windows** (varsayılan pool hata verirse `--pool=solo`):

```powershell
cd backend
.venv\Scripts\activate
celery -A app.worker worker --pool=solo --loglevel=info
```

Veya: `.\run_worker_win.bat`

**Linux / macOS:**

```bash
cd backend
source .venv/bin/activate
celery -A app.worker worker --loglevel=info
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Tarayıcı: http://localhost:5173 — API: http://localhost:8000

---

## Ortam değişkenleri

| Değişken | Açıklama |
|----------|----------|
| `DATABASE_URL` | SQLite veya PostgreSQL (async) |
| `REDIS_URL` | Celery broker/backend |
| `MAX_CRAWL_PAGES` | Crawl başına max sayfa (varsayılan 2000) |
| `MAX_CRAWL_DEPTH` | Max BFS derinliği (varsayılan 5) |
| `CRAWL_POST_RATE_LIMIT_PER_MINUTE` | Crawl başlatma limiti (varsayılan 5/dk) |
| `CRAWL_TASK_TIMEOUT_SECONDS` | Celery crawl task soft limit (varsayılan 3600) |

(SERP/PageSpeed anahtarları mevcut tek sayfa ve keyword akışı için isteğe bağlı.)

---

## API uç noktaları

### Mevcut (tek sayfa / keyword)

| Metot | Uç nokta | Açıklama |
|-------|----------|----------|
| POST | `/api/analyze/site` | Body: `{"url": "..."}` → `job_id` |
| GET | `/api/analyze/site/{job_id}` | Site/sayfa analiz sonucu |
| POST | `/api/analyze/keywords` | Body: `{"site_url": "...", "keywords": [...]}` → `keyword_job_id` |
| GET | `/api/analyze/keywords/{job_id}` | Anahtar kelime raporu |

### Crawl (MODULE A)

| Metot | Uç nokta | Açıklama |
|-------|----------|----------|
| POST | `/api/crawl/site` | Body: `{"site_url", "max_pages", "max_depth", "respect_robots"}` → `job_id` |
| GET | `/api/crawl/site/{job_id}` | Crawl durumu, sayfalar, kırık/orphan, redirect chain |

### Indexability (MODULE B)

| Metot | Uç nokta | Açıklama |
|-------|----------|----------|
| POST | `/api/indexability/analyze` | Body: `{"crawl_job_id"}` → `job_id` |
| GET | `/api/indexability/{job_id}` | Indexability sorun listesi |

### Technical SEO (MODULE C)

| Metot | Uç nokta | Açıklama |
|-------|----------|----------|
| POST | `/api/technical-seo/run` | Body: `{"crawl_job_id"}` → `job_id` |
| GET | `/api/technical-seo/{job_id}` | Sayfa skorları ve sorunlar |

### Site yapısı (MODULE D)

| Metot | Uç nokta | Açıklama |
|-------|----------|----------|
| GET | `/api/structure/{crawl_job_id}` | Orphan, zayıf/hub sayfalar, derinlik, öneriler |

### Değişiklik takibi (MODULE E)

| Metot | Uç nokta | Açıklama |
|-------|----------|----------|
| GET | `/api/changes/{url}` | URL için snapshot geçmişi ve son değişiklikler (url encoded) |

### Şablon analizi (MODULE F)

| Metot | Uç nokta | Açıklama |
|-------|----------|----------|
| GET | `/api/templates/{crawl_job_id}` | URL pattern grupları, ortalama skor, yaygın sorunlar |

İşlemler asenkron: POST ile job alırsınız, GET ile polling yaparak sonucu alırsınız.

---

## Crawl limitleri ve güvenlik

- **Sadece hedef domain:** Tüm keşif ve istekler `is_same_domain` ile filtrelenir.
- **robots.txt:** `respect_robots: true` ile sitemap kaynağı kullanılır; isteğe bağlı path disallow.
- **Rate limit:** Crawl başlatma POST’u IP başına dakikada N istek ile sınırlı (config: `crawl_post_rate_limit_per_minute`).
- **Timeout:** İstek başına `crawl_request_timeout`; Celery task için `crawl_task_timeout_seconds` (soft limit).
- **Retry:** Crawl task’ı güvenli şekilde yeniden denenecek şekilde (acks_late, retries) yapılandırılır.

---

## Testler

```bash
cd backend
.venv\Scripts\activate
python -m pytest tests/ -v
```

- Unit: URL normalizasyonu, robots parse, sitemap parse.
- Integration: Crawl POST/GET akışı (mock).

---

## Canlıya alma (Plesk subdomain)

Plesk üzerinde subdomain ile yayına almak ve `git pull` sonrası çalışmaya devam etmesi için:

- **Rehber:** [docs/DEPLOYMENT_PLESK.md](docs/DEPLOYMENT_PLESK.md)
- **Docker (önerilen):** Plesk’te **Docker Proxy Rules** ile tek komut: `docker compose up -d --build`. Subdomain’i `http://127.0.0.1:5173` (frontend container) hedefine yönlendirin. Güncelleme: `./deploy-docker.sh` veya `git pull && docker compose up -d --build`.
- **Manuel:** Subdomain root → `frontend/dist`, `/api` → backend proxy; güncelleme: `./deploy.sh` (pull + build + systemd restart).
