"""
Technical SEO işleri ve sayfa skorları (MODULE C).
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, JSON

from app.db import Base


class TechnicalSeoJob(Base):
    """Technical SEO analiz işi (crawl sonucu üzerinden)."""
    __tablename__ = "technical_seo_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    crawl_job_id = Column(Integer, ForeignKey("crawl_jobs.id"), nullable=False, index=True)
    status = Column(String(32), default="pending", index=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class TechnicalPageScore(Base):
    """Sayfa bazında teknik SEO skoru ve sorunlar."""
    __tablename__ = "technical_page_scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    technical_seo_job_id = Column(Integer, ForeignKey("technical_seo_jobs.id"), nullable=False, index=True)
    url = Column(String(2048), nullable=False, index=True)
    score = Column(Integer, nullable=False)  # 0-100
    issues = Column(JSON, nullable=True)  # [{"type", "severity", "detail"}, ...]
    created_at = Column(DateTime, default=datetime.utcnow)
