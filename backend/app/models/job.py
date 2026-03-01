"""
Analiz işleri (site analizi, anahtar kelime analizi).

Kuyruk görevlerinin durumu ve sonuçları.
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, JSON, Enum, Boolean
import enum

from app.db import Base


class JobStatus(str, enum.Enum):
    """İş durumu."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AnalysisJob(Base):
    """
    Site analizi işi.

    @var site_url Kullanıcının girdiği URL
    @var status İş durumu
    @var result_json Tam rapor (JSON)
    @var error_message Hata durumunda mesaj
    """

    __tablename__ = "analysis_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    site_url = Column(String(2048), nullable=False, index=True)
    single_page = Column(Boolean, default=False, nullable=False)  # True: sadece bu URL taranır
    status = Column(String(32), default=JobStatus.PENDING.value, index=True)
    result_json = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class KeywordJob(Base):
    """
    Anahtar kelime analizi işi.

    @var site_url Hedef site
    @var keywords Anahtar kelimeler (JSON list)
    @var status İş durumu
    @var result_json Rapor (sıra, yapılanlar, yapılacaklar)
    @var error_message Hata mesajı
    """

    __tablename__ = "keyword_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    site_url = Column(String(2048), nullable=False, index=True)
    keywords = Column(JSON, nullable=False)  # list[str]
    status = Column(String(32), default=JobStatus.PENDING.value, index=True)
    result_json = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
