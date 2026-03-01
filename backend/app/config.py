"""
Uygulama yapılandırması.

Ortam değişkenleri ile yönetilir; .env veya docker-compose üzerinden set edilir.
"""
from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache

# Proje kökündeki .env (backend/ içinden çalıştırıldığında da yüklensin)
_ROOT_ENV = Path(__file__).resolve().parent.parent.parent / ".env"


class Settings(BaseSettings):
    """Uygulama ayarları."""

    app_name: str = "SEO Analiz API"
    debug: bool = False

    # Veritabanı (SQLite varsayılan, prod'da PostgreSQL)
    database_url: str = "sqlite+aiosqlite:///./seo_analysis.db"

    # Redis (Celery kuyruk)
    redis_url: str = "redis://localhost:6379/0"

    # Harici API'ler (opsiyonel)
    pagespeed_api_key: str | None = None
    serp_api_key: str | None = None
    serp_provider: str = "serpapi"  # serpapi | serphouse | dataforseo

    # Crawl limitleri
    max_urls_per_site: int = 100
    crawl_delay_seconds: float = 0.5
    max_crawl_pages: int = 2000
    max_crawl_depth: int = 5
    crawl_request_timeout: float = 20.0
    crawl_task_timeout_seconds: int = 3600  # Celery soft time limit (1 saat)
    crawl_post_rate_limit_per_minute: int = 5  # POST /api/crawl/site için

    # SERP
    serp_max_results: int = 100  # İlk 100 sıra

    class Config:
        env_file = [".env", str(_ROOT_ENV)] if _ROOT_ENV.exists() else ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """Yapılandırma singleton."""
    return Settings()
