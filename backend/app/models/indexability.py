"""
Indexability işleri ve sayfa sorunları (MODULE B).
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, Boolean

from app.db import Base


class IndexabilityJob(Base):
    """
    Indexability analiz işi (bir crawl sonucu üzerinden).

    @var crawl_job_id İlişkili crawl işi
    @var status pending | running | completed | failed
    """
    __tablename__ = "indexability_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    crawl_job_id = Column(Integer, ForeignKey("crawl_jobs.id"), nullable=False, index=True)
    status = Column(String(32), default="pending", index=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PageIssue(Base):
    """
    Tek sayfa için indexability sorunu.

    @var indexability_job_id İlişkili iş
    @var url Sayfa URL
    @var issue_type canonical_missing, canonical_mismatch, noindex, nofollow, x_robots, robots_blocked, duplicate_title, duplicate_h1, near_duplicate
    @var severity critical | warning | improvement
    @var detail İnsan tarafı okunabilir açıklama
    @var canonical_target Canonical hedef URL (uyumsuzlukta)
    @var is_duplicate Duplicate / near-duplicate işareti
    """
    __tablename__ = "page_issues"

    id = Column(Integer, primary_key=True, autoincrement=True)
    indexability_job_id = Column(Integer, ForeignKey("indexability_jobs.id"), nullable=False, index=True)
    url = Column(String(2048), nullable=False, index=True)
    issue_type = Column(String(64), nullable=False)
    severity = Column(String(32), nullable=False)
    detail = Column(Text, nullable=True)
    canonical_target = Column(String(2048), nullable=True)
    is_duplicate = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
