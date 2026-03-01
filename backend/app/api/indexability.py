"""
Indexability API (MODULE B).

POST /api/indexability/analyze → 202 + job_id (crawl_job_id ile)
GET  /api/indexability/{job_id} → durum + issues listesi
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.db import get_session
from app.models.crawl import CrawlJob, CrawlPage
from app.models.indexability import IndexabilityJob, PageIssue
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()


class IndexabilityAnalyzeRequest(BaseModel):
    """Indexability analizi isteği."""
    crawl_job_id: int


class IndexabilityAnalyzeResponse(BaseModel):
    """Indexability başlatıldı yanıtı."""
    job_id: int
    status: str = "pending"
    message: str = "Indexability analizi kuyruğa alındı."


@router.post("/analyze", response_model=IndexabilityAnalyzeResponse, status_code=202)
async def start_indexability(
    body: IndexabilityAnalyzeRequest,
    session: AsyncSession = Depends(get_session),
):
    """Crawl sonucu üzerinden indexability analizi başlatır."""
    r = await session.execute(select(CrawlJob).where(CrawlJob.id == body.crawl_job_id))
    crawl_job = r.scalar_one_or_none()
    if not crawl_job:
        raise HTTPException(status_code=404, detail="Crawl işi bulunamadı.")
    if crawl_job.status != "completed":
        raise HTTPException(status_code=400, detail="Crawl tamamlanmış olmalı.")

    job = IndexabilityJob(crawl_job_id=body.crawl_job_id, status="pending")
    session.add(job)
    await session.flush()
    await session.refresh(job)
    try:
        from app.worker import run_indexability
        run_indexability.delay(job.id)
    except Exception:
        pass
    return IndexabilityAnalyzeResponse(job_id=job.id, status=job.status)


@router.get("/{job_id}")
async def get_indexability_result(
    job_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Indexability işinin durumu ve sorun listesi."""
    r = await session.execute(select(IndexabilityJob).where(IndexabilityJob.id == job_id))
    job = r.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Indexability işi bulunamadı.")

    issues_r = await session.execute(
        select(PageIssue).where(PageIssue.indexability_job_id == job_id).order_by(PageIssue.id)
    )
    issues = issues_r.scalars().all()
    issues_data = [
        {
            "url": i.url,
            "issue_type": i.issue_type,
            "severity": i.severity,
            "detail": i.detail,
            "canonical_target": i.canonical_target,
            "is_duplicate": i.is_duplicate,
        }
        for i in issues
    ]
    return {
        "job_id": job.id,
        "crawl_job_id": job.crawl_job_id,
        "status": job.status,
        "error_message": job.error_message,
        "issues": issues_data,
        "issues_count": len(issues_data),
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }
