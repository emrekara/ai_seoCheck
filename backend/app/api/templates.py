"""
Template grouping API (MODULE F). GET /api/templates/{crawl_job_id}
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models.crawl import CrawlJob, CrawlPage
from app.models.technical_seo import TechnicalSeoJob, TechnicalPageScore
from app.services.template_grouping import group_pages_by_template

router = APIRouter()


@router.get("/{crawl_job_id}")
async def get_template_groups(
    crawl_job_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Crawl işi için şablon grupları (URL pattern, ortalama skor, yaygın sorunlar)."""
    r = await session.execute(select(CrawlJob).where(CrawlJob.id == crawl_job_id))
    job = r.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl işi bulunamadı.")
    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Crawl tamamlanmış olmalı.")

    pages_r = await session.execute(select(CrawlPage).where(CrawlPage.crawl_job_id == crawl_job_id))
    pages = pages_r.scalars().all()
    pages_data = [{"url": p.url, "final_url": p.final_url} for p in pages]

    scores_job = await session.execute(
        select(TechnicalSeoJob).where(TechnicalSeoJob.crawl_job_id == crawl_job_id, TechnicalSeoJob.status == "completed").limit(1)
    )
    tech_job = scores_job.scalar_one_or_none()
    page_scores = {}
    page_issues = {}
    if tech_job:
        scores_r = await session.execute(
            select(TechnicalPageScore).where(TechnicalPageScore.technical_seo_job_id == tech_job.id)
        )
        for s in scores_r.scalars().all():
            page_scores[s.url] = s.score
            page_issues[s.url] = s.issues or []

    groups = group_pages_by_template(pages_data, page_scores=page_scores or None, page_issues=page_issues or None)
    return {"crawl_job_id": crawl_job_id, "groups": groups}
