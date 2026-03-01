"""
Site crawl işleri ve sayfa/link sonuçları (MODULE A).

CrawlJob: tek site crawl görevi.
CrawlPage: crawl edilen her sayfa (url, status, depth, redirect chain, in/out link).
CrawlLink: sayfa–sayfa link grafı (internal/external).
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, JSON, Boolean

from app.db import Base


class CrawlJob(Base):
    """
    Site crawl işi.

    @var site_url Taranacak site kök URL
    @var max_pages Maksimum sayfa sayısı
    @var max_depth Maksimum tıklama derinliği
    @var respect_robots robots.txt'e uyulsun mu
    @var status pending | running | completed | failed
    @var progress_current / progress_total Polling için ilerleme
    @var sitemap_urls Sitemap'ten çıkan URL listesi (JSON)
    """
    __tablename__ = "crawl_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    site_url = Column(String(2048), nullable=False, index=True)
    max_pages = Column(Integer, nullable=False, default=2000)
    max_depth = Column(Integer, nullable=False, default=5)
    respect_robots = Column(Boolean, default=True, nullable=False)
    status = Column(String(32), default="pending", index=True)
    error_message = Column(Text, nullable=True)
    total_crawled = Column(Integer, default=0)
    total_broken = Column(Integer, default=0)
    total_orphans = Column(Integer, default=0)
    sitemap_urls = Column(JSON, nullable=True)  # list[str]
    progress_current = Column(Integer, default=0)
    progress_total = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CrawlPage(Base):
    """
    Crawl edilmiş tek sayfa.

    @var crawl_job_id İlişkili crawl işi
    @var url İstek atılan URL
    @var final_url Yönlendirmeler sonrası son URL
    @var status_code HTTP durum kodu
    @var response_time_ms Yanıt süresi (ms)
    @var content_type Content-Type header
    @var depth BFS derinliği (0 = başlangıç)
    @var redirect_chain [url1, url2, ...] (JSON)
    @var in_link_count Bu sayfaya gelen internal link sayısı (sonradan güncellenebilir)
    @var out_link_count Bu sayfadan çıkan internal link sayısı
    @var from_sitemap Sitemap'te bulundu mu
    @var is_broken 4xx/5xx ise True
    @var has_redirect_loop Döngü tespit edildi mi
    """
    __tablename__ = "crawl_pages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    crawl_job_id = Column(Integer, ForeignKey("crawl_jobs.id"), nullable=False, index=True)
    url = Column(String(2048), nullable=False, index=True)
    final_url = Column(String(2048), nullable=True)
    status_code = Column(Integer, nullable=True)
    response_time_ms = Column(Integer, nullable=True)
    content_type = Column(String(256), nullable=True)
    depth = Column(Integer, default=0)
    redirect_chain = Column(JSON, nullable=True)  # list[str]
    in_link_count = Column(Integer, default=0)
    out_link_count = Column(Integer, default=0)
    from_sitemap = Column(Boolean, default=False)
    is_broken = Column(Boolean, default=False)
    has_redirect_loop = Column(Boolean, default=False)
    title = Column(String(512), nullable=True)
    canonical_url = Column(String(2048), nullable=True)
    noindex = Column(Boolean, default=False)
    nofollow = Column(Boolean, default=False)
    word_count = Column(Integer, nullable=True)
    meta_description = Column(Text, nullable=True)
    crawled_at = Column(DateTime, default=datetime.utcnow)


class CrawlLink(Base):
    """
    Sayfa–hedef link (graf için).

    @var crawl_job_id İlişkili crawl işi
    @var source_page_id Kaynak CrawlPage id
    @var target_url Hedef URL (aynı veya farklı domain)
    @var link_type internal | external
    """
    __tablename__ = "crawl_links"

    id = Column(Integer, primary_key=True, autoincrement=True)
    crawl_job_id = Column(Integer, ForeignKey("crawl_jobs.id"), nullable=False, index=True)
    source_page_id = Column(Integer, ForeignKey("crawl_pages.id"), nullable=False, index=True)
    target_url = Column(String(2048), nullable=False)
    link_type = Column(String(16), nullable=False)  # 'internal' | 'external'
