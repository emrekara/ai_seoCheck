"""
Site ve anahtar kelime analizi endpoint'leri.

POST /api/analyze/site → 202 + job_id
GET /api/analyze/site/{job_id} → durum + sonuç
POST /api/analyze/keywords → 202 + keyword_job_id
GET /api/analyze/keywords/{job_id} → rapor
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models.job import AnalysisJob, KeywordJob, JobStatus
from app.services.cache import get_cached_site_job, set_cached_site_job, get_cached_keyword_job, set_cached_keyword_job
from app.api.rate_limit import check_rate_limit

# Rate limit sadece analiz başlatan POST'lara uygulanır; GET (durum sorgulama/polling) sınırsız.
router = APIRouter()


class SiteAnalyzeRequest(BaseModel):
    """Site analizi isteği — yalnızca verilen URL taranır."""
    url: str


class SiteAnalyzeResponse(BaseModel):
    """Site analizi başlatıldı yanıtı."""
    job_id: int
    status: str = "pending"
    message: str = "Analiz kuyruğa alındı."


class KeywordsAnalyzeRequest(BaseModel):
    """Anahtar kelime analizi isteği."""
    site_url: str
    keywords: list[str]


class KeywordsAnalyzeResponse(BaseModel):
    """Anahtar kelime analizi başlatıldı yanıtı."""
    keyword_job_id: int
    status: str = "pending"
    message: str = "Anahtar kelime analizi kuyruğa alındı."


@router.post("/site", response_model=SiteAnalyzeResponse, status_code=202)
async def start_site_analysis(
    body: SiteAnalyzeRequest,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(check_rate_limit),
):
    """
    Site analizi başlatır; iş kuyruğa alınır.

    @param body URL (site adresi)
    @param session DB oturumu
    @return job_id ve durum
    """
    url = body.url.strip()
    cached_id = get_cached_site_job(url)
    if cached_id is not None:
        return SiteAnalyzeResponse(job_id=cached_id, status="completed", message="Önbellekteki son analiz kullanıldı.")
    job = AnalysisJob(site_url=url, status=JobStatus.PENDING.value)
    session.add(job)
    await session.flush()
    await session.refresh(job)
    try:
        from app.worker import run_site_analysis
        run_site_analysis.delay(job.id)
    except Exception:
        pass
    return SiteAnalyzeResponse(job_id=job.id, status=job.status, message="Bu URL analiz kuyruğa alındı.")


@router.get("/site/{job_id}")
async def get_site_analysis_result(
    job_id: int,
    session: AsyncSession = Depends(get_session),
):
    """
    Site analizi işinin durumu ve sonucu.

    @param job_id Analiz iş ID
    @param session DB oturumu
    @return status, result_json (tamamlandıysa), error_message (hata varsa)
    """
    result = await session.execute(select(AnalysisJob).where(AnalysisJob.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="İş bulunamadı.")
    return {
        "job_id": job.id,
        "site_url": job.site_url,
        "status": job.status,
        "result": job.result_json,
        "error_message": job.error_message,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }


@router.post("/keywords", response_model=KeywordsAnalyzeResponse, status_code=202)
async def start_keywords_analysis(
    body: KeywordsAnalyzeRequest,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(check_rate_limit),
):
    """
    Anahtar kelime analizi başlatır (SERP ilk 100 + öneri).

    @param body site_url ve keywords
    @param session DB oturumu
    @return keyword_job_id ve durum
    """
    if not body.keywords:
        raise HTTPException(status_code=400, detail="En az bir anahtar kelime gerekli.")
    site_url = body.site_url.strip()
    keywords_tuple = tuple(body.keywords)
    cached_id = get_cached_keyword_job(site_url, keywords_tuple)
    if cached_id is not None:
        return KeywordsAnalyzeResponse(keyword_job_id=cached_id, status="completed", message="Önbellekteki son rapor kullanıldı.")
    job = KeywordJob(
        site_url=site_url,
        keywords=body.keywords,
        status=JobStatus.PENDING.value,
    )
    session.add(job)
    await session.flush()
    await session.refresh(job)
    try:
        from app.worker import run_keyword_analysis
        run_keyword_analysis.delay(job.id)
    except Exception:
        pass
    return KeywordsAnalyzeResponse(keyword_job_id=job.id, status=job.status)


@router.get("/keywords/{job_id}")
async def get_keywords_analysis_result(
    job_id: int,
    session: AsyncSession = Depends(get_session),
):
    """
    Anahtar kelime analizi raporu.

    @param job_id Keyword job ID
    @param session DB oturumu
    @return status, result (sıralar, yapılanlar, yapılacaklar)
    """
    result = await session.execute(select(KeywordJob).where(KeywordJob.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="İş bulunamadı.")
    return {
        "job_id": job.id,
        "site_url": job.site_url,
        "keywords": job.keywords,
        "status": job.status,
        "result": job.result_json,
        "error_message": job.error_message,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }
