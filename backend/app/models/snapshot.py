"""
URL snapshot (MODULE E): crawl/audit anında sayfa durumu.
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Text, Boolean

from app.db import Base


class Snapshot(Base):
    """
    Tek URL için anlık görüntü (title, meta, H1, canonical, status, word_count, internal links).
    """
    __tablename__ = "snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    url = Column(String(2048), nullable=False, index=True)
    site_url = Column(String(2048), nullable=True, index=True)
    title = Column(String(512), nullable=True)
    meta_description = Column(Text, nullable=True)
    h1 = Column(String(512), nullable=True)
    canonical = Column(String(2048), nullable=True)
    noindex = Column(Boolean, default=False)
    status_code = Column(Integer, nullable=True)
    word_count = Column(Integer, nullable=True)
    internal_links_count = Column(Integer, nullable=True)
    captured_at = Column(DateTime, default=datetime.utcnow)
