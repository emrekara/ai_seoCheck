"""
Change tracking API (MODULE E). GET /api/changes/{url} — son snapshot ve öncekiyle diff.
"""
from urllib.parse import unquote
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models.snapshot import Snapshot
from app.services.change_tracking import diff_snapshots

router = APIRouter()


def _snapshot_to_dict(s: Snapshot) -> dict:
    return {
        "id": s.id,
        "url": s.url,
        "site_url": s.site_url,
        "title": s.title,
        "meta_description": s.meta_description,
        "h1": s.h1,
        "canonical": s.canonical,
        "noindex": s.noindex,
        "status_code": s.status_code,
        "word_count": s.word_count,
        "internal_links_count": s.internal_links_count,
        "captured_at": s.captured_at.isoformat() if s.captured_at else None,
    }


@router.get("/{url:path}")
async def get_changes(
    url: str,
    session: AsyncSession = Depends(get_session),
    before: int | None = Query(None, description="Önceki snapshot id"),
    after: int | None = Query(None, description="Sonraki snapshot id"),
):
    """
    URL için snapshot geçmişi veya iki snapshot arası diff.
    URL path olarak verilir (örn. /api/changes/https%3A%2F%2Fexample.com%2Fpage).
    """
    url = unquote(url)
    if not url.startswith("http"):
        url = "https://" + url
    result = await session.execute(
        select(Snapshot).where(Snapshot.url == url).order_by(desc(Snapshot.captured_at)).limit(20)
    )
    snapshots = result.scalars().all()
    if not snapshots:
        return {"url": url, "snapshots": [], "changes": []}

    if before is not None and after is not None:
        old_s = next((s for s in snapshots if s.id == before), None)
        new_s = next((s for s in snapshots if s.id == after), None)
        if not old_s or not new_s:
            raise HTTPException(status_code=404, detail="Snapshot bulunamadı.")
        old_d = _snapshot_to_dict(old_s)
        new_d = _snapshot_to_dict(new_s)
        changes = diff_snapshots(old_d, new_d)
        return {"url": url, "old": old_d, "new": new_d, "changes": changes}

    latest = snapshots[0]
    prev = snapshots[1] if len(snapshots) > 1 else None
    changes = []
    if prev:
        changes = diff_snapshots(_snapshot_to_dict(prev), _snapshot_to_dict(latest))
    return {
        "url": url,
        "latest": _snapshot_to_dict(latest),
        "snapshots": [_snapshot_to_dict(s) for s in snapshots],
        "changes": changes,
    }
