"""
Site structure API (MODULE D). Crawl sonucu üzerinden yapı raporu (GET).
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models.crawl import CrawlJob, CrawlPage
from app.services.structure_engine import analyze_structure

router = APIRouter()


@router.get("/{crawl_job_id}")
async def get_structure_report(
    crawl_job_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Crawl işi için site yapı raporu (orphan, weak, hub, depth)."""
    r = await session.execute(select(CrawlJob).where(CrawlJob.id == crawl_job_id))
    job = r.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl işi bulunamadı.")
    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Crawl tamamlanmış olmalı.")

    pages_r = await session.execute(
        select(CrawlPage).where(CrawlPage.crawl_job_id == crawl_job_id)
    )
    pages = pages_r.scalars().all()
    pages_data = [
        {
            "url": p.url,
            "final_url": p.final_url,
            "in_link_count": p.in_link_count,
            "out_link_count": p.out_link_count,
            "depth": p.depth,
            "from_sitemap": p.from_sitemap,
        }
        for p in pages
    ]
    sitemap_urls = job.sitemap_urls or []
    report = analyze_structure(pages_data, sitemap_urls)
    return {"crawl_job_id": crawl_job_id, "report": report}
