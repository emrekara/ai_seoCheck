"""
Technical SEO API (MODULE C).
POST /api/technical-seo/run → 202 + job_id
GET  /api/technical-seo/{job_id} → durum + sayfa skorları
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.db import get_session
from app.models.crawl import CrawlJob, CrawlPage
from app.models.technical_seo import TechnicalSeoJob, TechnicalPageScore
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()


class TechnicalSeoRunRequest(BaseModel):
    crawl_job_id: int


class TechnicalSeoRunResponse(BaseModel):
    job_id: int
    status: str = "pending"
    message: str = "Technical SEO analizi kuyruğa alındı."


@router.post("/run", response_model=TechnicalSeoRunResponse, status_code=202)
async def start_technical_seo(body: TechnicalSeoRunRequest, session: AsyncSession = Depends(get_session)):
    r = await session.execute(select(CrawlJob).where(CrawlJob.id == body.crawl_job_id))
    crawl_job = r.scalar_one_or_none()
    if not crawl_job:
        raise HTTPException(status_code=404, detail="Crawl işi bulunamadı.")
    if crawl_job.status != "completed":
        raise HTTPException(status_code=400, detail="Crawl tamamlanmış olmalı.")
    job = TechnicalSeoJob(crawl_job_id=body.crawl_job_id, status="pending")
    session.add(job)
    await session.flush()
    await session.refresh(job)
    try:
        from app.worker import run_technical_seo
        run_technical_seo.delay(job.id)
    except Exception:
        pass
    return TechnicalSeoRunResponse(job_id=job.id, status=job.status)


@router.get("/{job_id}")
async def get_technical_seo_result(job_id: int, session: AsyncSession = Depends(get_session)):
    r = await session.execute(select(TechnicalSeoJob).where(TechnicalSeoJob.id == job_id))
    job = r.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Technical SEO işi bulunamadı.")
    scores_r = await session.execute(
        select(TechnicalPageScore).where(TechnicalPageScore.technical_seo_job_id == job_id).order_by(TechnicalPageScore.id)
    )
    scores = scores_r.scalars().all()
    scores_data = [{"url": s.url, "score": s.score, "issues": s.issues or []} for s in scores]
    avg = sum(s.score for s in scores) / len(scores) if scores else 0
    return {
        "job_id": job.id,
        "crawl_job_id": job.crawl_job_id,
        "status": job.status,
        "error_message": job.error_message,
        "average_score": round(avg, 1),
        "pages": scores_data,
        "created_at": job.created_at.isoformat() if job.created_at else None,
    }
