"""
Veritabanı modelleri.

Site, Sayfa, Analiz görevi, SERP sonucu, Anahtar kelime raporu, Crawl (MODULE A).
"""
from app.models.site import Site, Page
from app.models.job import AnalysisJob, KeywordJob
from app.models.serp import SerpResult, RankingMatch
from app.models.report import KeywordReport
from app.models.crawl import CrawlJob, CrawlPage, CrawlLink
from app.models.indexability import IndexabilityJob, PageIssue
from app.models.technical_seo import TechnicalSeoJob, TechnicalPageScore
from app.models.snapshot import Snapshot

__all__ = [
    "Site",
    "Page",
    "AnalysisJob",
    "KeywordJob",
    "SerpResult",
    "RankingMatch",
    "KeywordReport",
    "CrawlJob",
    "CrawlPage",
    "CrawlLink",
    "IndexabilityJob",
    "PageIssue",
    "TechnicalSeoJob",
    "TechnicalPageScore",
    "Snapshot",
]
