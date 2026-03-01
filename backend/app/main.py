"""
SEO Analiz API - Ana giriş noktası.

FastAPI uygulaması; site analizi ve anahtar kelime raporlama endpoint'leri.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.api import health, analyze, crawl, indexability, technical_seo, structure, changes, templates, page_keyword_check
from app.db import engine, Base
from app.models import (
    Site,
    Page,
    AnalysisJob,
    KeywordJob,
    SerpResult,
    RankingMatch,
    KeywordReport,
    CrawlJob,
    CrawlPage,
    CrawlLink,
    IndexabilityJob,
    PageIssue,
    TechnicalSeoJob,
    TechnicalPageScore,
    Snapshot,
)

settings = get_settings()


def _add_single_page_column_if_missing(conn):
    """Mevcut DB'de analysis_jobs.single_page sütunu yoksa ekler (SQLite)."""
    from sqlalchemy import text
    try:
        conn.execute(text("ALTER TABLE analysis_jobs ADD COLUMN single_page INTEGER DEFAULT 0"))
    except Exception:
        pass


def _add_crawl_pages_meta_columns_if_missing(conn):
    """crawl_pages tablosuna title, canonical_url, noindex, nofollow sütunları ekler (varsa atla)."""
    from sqlalchemy import text
    for col, sql_type in [
        ("title", "VARCHAR(512)"),
        ("canonical_url", "VARCHAR(2048)"),
        ("noindex", "INTEGER DEFAULT 0"),
        ("nofollow", "INTEGER DEFAULT 0"),
        ("word_count", "INTEGER"),
        ("meta_description", "TEXT"),
    ]:
        try:
            conn.execute(text(f"ALTER TABLE crawl_pages ADD COLUMN {col} {sql_type}"))
        except Exception:
            pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Uygulama başlangıcında tabloları oluştur ve gerekirse sütun ekle."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_add_single_page_column_if_missing)
        await conn.run_sync(_add_crawl_pages_meta_columns_if_missing)
    yield
    await engine.dispose()


app = FastAPI(
    lifespan=lifespan,
    title=settings.app_name,
    description="Site SEO altyapısı ve anahtar kelime (ilk 100 sıra) analiz API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(analyze.router, prefix="/api/analyze", tags=["Analiz"])
app.include_router(crawl.router, prefix="/api/crawl", tags=["Crawl"])
app.include_router(indexability.router, prefix="/api/indexability", tags=["Indexability"])
app.include_router(technical_seo.router, prefix="/api/technical-seo", tags=["Technical SEO"])
app.include_router(structure.router, prefix="/api/structure", tags=["Structure"])
app.include_router(changes.router, prefix="/api/changes", tags=["Changes"])
app.include_router(templates.router, prefix="/api/templates", tags=["Templates"])
app.include_router(page_keyword_check.router, prefix="/api", tags=["Page keyword check"])


@app.get("/")
def root():
    """Kök endpoint."""
    return {"service": settings.app_name, "docs": "/docs"}
