"""
SERP ve sıra eşlemesi modelleri.

İlk 100 sonuç ve hedef domain'in sıraları (isteğe bağlı ayrı tablo; ana sonuç KeywordJob.result_json içinde de tutulabilir).
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, JSON

from app.db import Base


class SerpResult(Base):
    """
    Anahtar kelime başına SERP sonucu (ilk 100 kayıt özeti).

    @var keyword Anahtar kelime
    @var job_id KeywordJob id
    @var results_json [{position, url, domain, title, snippet}, ...]
    """

    __tablename__ = "serp_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    keyword = Column(String(512), nullable=False, index=True)
    keyword_job_id = Column(Integer, ForeignKey("keyword_jobs.id"), nullable=True, index=True)
    results_json = Column(JSON, nullable=False)
    fetched_at = Column(DateTime, default=datetime.utcnow)


class RankingMatch(Base):
    """
    Hedef domain'in SERP'te bulunduğu sıralar.

    @var keyword Anahtar kelime
    @var target_domain Hedef domain
    @var positions Sıra numaraları (JSON list)
    @var matches_json [{position, url, title, snippet}, ...]
    """

    __tablename__ = "ranking_matches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    keyword = Column(String(512), nullable=False, index=True)
    target_domain = Column(String(255), nullable=False, index=True)
    positions = Column(JSON, nullable=False)  # list[int]
    matches_json = Column(JSON, nullable=False)
    in_top_100 = Column(Integer, nullable=False)  # 1=True, 0=False
