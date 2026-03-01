"""
Anahtar kelime raporu (özet tablo; detay KeywordJob.result_json'da).
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, JSON

from app.db import Base


class KeywordReport(Base):
    """
    Anahtar kelime raporu özeti.

    @var site_id İlişkili site (opsiyonel)
    @var keyword_job_id İlişkili KeywordJob
    @var keyword Anahtar kelime
    @var positions Hedef sitenin sıraları (örn. [3, 17])
    @var in_top_100 1=evet, 0=hayır
    @var done_list Yapılanlar (JSON list)
    @var todo_list Yapılacaklar (JSON list)
    """

    __tablename__ = "keyword_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=True, index=True)
    keyword_job_id = Column(Integer, ForeignKey("keyword_jobs.id"), nullable=True, index=True)
    keyword = Column(String(512), nullable=False, index=True)
    positions = Column(JSON, nullable=True)  # list[int]
    in_top_100 = Column(Integer, default=0)
    done_list = Column(JSON, nullable=True)
    todo_list = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
