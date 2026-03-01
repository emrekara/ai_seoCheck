"""
URL + anahtar kelime eşleşmesi: tek sayfada hangi kelimeler geçiyor ve SEO önerileri.

POST /api/page-keyword-check → 200 + sonuç (senkron yanıt).
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.page_keyword_analyzer import analyze_page_keywords

router = APIRouter()


class PageKeywordCheckRequest(BaseModel):
    """Sayfa–kelime kontrolü isteği."""
    url: str
    keywords: list[str]


@router.post("/page-keyword-check")
async def check_page_keywords(body: PageKeywordCheckRequest) -> dict:
    """
    Verilen URL'yi tarar; anahtar kelimelerin title/meta/H1/başlık/içerikte
    geçişini raporlar ve kural tabanlı SEO önerileri döner.
    """
    if not body.keywords:
        raise HTTPException(status_code=400, detail="En az bir anahtar kelime girin.")
    url = (body.url or "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="URL girin.")
    keywords = [k.strip() for k in body.keywords if k and k.strip()]
    if not keywords:
        raise HTTPException(status_code=400, detail="Geçerli en az bir anahtar kelime girin.")
    result = await analyze_page_keywords(url, keywords)
    return result
