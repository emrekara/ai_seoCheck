"""
Sağlık kontrolü endpoint'leri.

Servis ayakta mı, Redis/DB bağlantısı çalışıyor mu kontrolü.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.config import get_settings

router = APIRouter()


@router.get("/health")
def health_check():
    """
    Basit sağlık kontrolü.

    @return Servis adı ve durum
    """
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
    }


@router.get("/health/ready")
async def readiness_check(session: AsyncSession = Depends(get_session)):
    """
    Readiness: DB ve bağımlılıklar hazır mı.

    @param session Veritabanı oturumu (dependency)
    @return Detaylı hazırlık durumu
    """
    db_ok = False
    try:
        await session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass

    return {
        "status": "ready" if db_ok else "degraded",
        "database": "ok" if db_ok else "error",
    }
