"""
Site ve Sayfa modelleri.

Crawl sonuçlarının saklandığı tablolar.
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship

from app.db import Base


class Site(Base):
    """
    Analiz edilen site (domain).

    @var domain Normalize domain (örn. example.com)
    @var root_url Kök URL (https://example.com)
    @var robots_txt_status robots.txt HTTP durumu (200, 404, None)
    @var robots_txt_content robots.txt içeriği (özet)
    @var sitemap_urls Sitemap'ten çıkan URL listesi (JSON)
    @var analyzed_at Son analiz zamanı
    """

    __tablename__ = "sites"

    id = Column(Integer, primary_key=True, autoincrement=True)
    domain = Column(String(255), unique=True, nullable=False, index=True)
    root_url = Column(String(512), nullable=False)
    robots_txt_status = Column(Integer, nullable=True)
    robots_txt_content = Column(Text, nullable=True)
    sitemap_urls = Column(JSON, nullable=True)  # list[str]
    analyzed_at = Column(DateTime, default=datetime.utcnow)

    pages = relationship("Page", back_populates="site", cascade="all, delete-orphan")


class Page(Base):
    """
    Crawl edilmiş sayfa.

    @var site_id İlişkili site
    @var url Sayfa URL
    @var status_code HTTP durum kodu
    @var title <title>
    @var meta_description <meta name="description">
    @var canonical canonical URL
    @var noindex noindex var mı
    @var h1_h6_liste H1..H6 metinleri (JSON list)
    @var word_count Body kelime sayısı
    @var internal_link_count Site içi link sayısı
    @var external_link_count Site dışı link sayısı
    @var json_ld_types Bulunan JSON-LD tipleri (örn. ["Organization"])
    """

    __tablename__ = "pages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=False, index=True)
    url = Column(String(2048), nullable=False, index=True)
    status_code = Column(Integer, nullable=True)
    title = Column(String(512), nullable=True)
    meta_description = Column(Text, nullable=True)
    canonical = Column(String(2048), nullable=True)
    noindex = Column(Boolean, default=False)
    h1_h6_liste = Column(JSON, nullable=True)  # list[str]
    word_count = Column(Integer, nullable=True)
    internal_link_count = Column(Integer, default=0)
    external_link_count = Column(Integer, default=0)
    json_ld_types = Column(JSON, nullable=True)  # list[str]
    crawled_at = Column(DateTime, default=datetime.utcnow)

    site = relationship("Site", back_populates="pages")
