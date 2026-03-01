"""
Site crawl API (MODULE A).

POST /api/crawl/site → 202 + job_id
GET  /api/crawl/site/{job_id} → durum, progress, sonuç (sayfalar, redirect chains, broken, orphans)
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_session
from app.models.crawl import CrawlJob, CrawlPage, CrawlLink
from app.api.rate_limit import check_crawl_rate_limit
from app.config import get_settings

router = APIRouter()


class CrawlSiteRequest(BaseModel):
    """Site crawl isteği."""
    site_url: str = Field(..., min_length=1)
    max_pages: int = Field(default=2000, ge=1, le=10000)
    max_depth: int = Field(default=5, ge=0, le=20)
    respect_robots: bool = True


class CrawlSiteResponse(BaseModel):
    """Crawl başlatıldı yanıtı."""
    job_id: int
    status: str = "pending"
    message: str = "Crawl kuyruğa alındı."


@router.post("/site", response_model=CrawlSiteResponse, status_code=202)
async def start_crawl(
    body: CrawlSiteRequest,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(check_crawl_rate_limit),
):
    """
    Site crawl başlatır; iş Celery kuyruğa alınır.

    @param body site_url, max_pages, max_depth, respect_robots
    @return job_id, status
    """
    settings = get_settings()
    max_pages = min(body.max_pages, settings.max_crawl_pages)
    max_depth = min(body.max_depth, settings.max_crawl_depth)
    site_url = body.site_url.strip()

    job = CrawlJob(
        site_url=site_url,
        max_pages=max_pages,
        max_depth=max_depth,
        respect_robots=body.respect_robots,
        status="pending",
        progress_total=max_pages,
    )
    session.add(job)
    await session.flush()
    await session.refresh(job)
    try:
        from app.worker import run_site_crawl
        run_site_crawl.delay(job.id)
    except Exception:
        pass
    return CrawlSiteResponse(job_id=job.id, status=job.status)


@router.get("/site/{job_id}")
async def get_crawl_result(
    job_id: int,
    session: AsyncSession = Depends(get_session),
):
    """
    Crawl işinin durumu ve sonucu.

    @return status, progress_current, progress_total, pages, redirect_chains, broken_links, orphan_urls, summary
    """
    result = await session.execute(
        select(CrawlJob).where(CrawlJob.id == job_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl işi bulunamadı.")

    pages_result = await session.execute(
        select(CrawlPage).where(CrawlPage.crawl_job_id == job_id).order_by(CrawlPage.id)
    )
    pages = pages_result.scalars().all()

    pages_data = [
        {
            "url": p.url,
            "final_url": p.final_url,
            "status_code": p.status_code,
            "response_time_ms": p.response_time_ms,
            "content_type": p.content_type,
            "depth": p.depth,
            "redirect_chain": p.redirect_chain or [],
            "in_link_count": p.in_link_count,
            "out_link_count": p.out_link_count,
            "from_sitemap": p.from_sitemap,
            "is_broken": p.is_broken,
            "has_redirect_loop": p.has_redirect_loop,
        }
        for p in pages
    ]

    redirect_chains = [
        p["redirect_chain"]
        for p in pages_data
        if len(p.get("redirect_chain") or []) > 1
    ]
    broken_links = [p["url"] for p in pages_data if p.get("is_broken")]
    crawled_urls = {p["url"] for p in pages_data}
    crawled_urls.update(p["final_url"] for p in pages_data if p.get("final_url"))
    sitemap_urls = job.sitemap_urls or []
    orphan_urls = [u for u in sitemap_urls if u not in crawled_urls]

    return {
        "job_id": job.id,
        "site_url": job.site_url,
        "status": job.status,
        "error_message": job.error_message,
        "progress_current": job.progress_current,
        "progress_total": job.progress_total,
        "result": {
            "pages": pages_data,
            "redirect_chains": redirect_chains,
            "broken_links": broken_links,
            "orphan_urls": orphan_urls,
            "summary": {
                "total_crawled": job.total_crawled,
                "total_broken": job.total_broken,
                "total_orphans": job.total_orphans,
            },
        },
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }
