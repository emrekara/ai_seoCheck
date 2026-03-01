"""
Celery worker: site analizi ve anahtar kelime analizi görevleri.

Redis kuyruk kullanır; backend ile aynı DB'ye yazar.
"""
from celery import Celery
from app.config import get_settings

settings = get_settings()
celery_app = Celery(
    "seo_analysis",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

# Sync DB (Celery sync çalışır)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
_db_url = settings.database_url.replace("+aiosqlite", "").replace("sqlite+aiosqlite", "sqlite")
if _db_url.startswith("sqlite"):
    _db_url = _db_url.replace("sqlite:///", "sqlite:///")  # path as-is
_engine = create_engine(_db_url)
_Session = sessionmaker(bind=_engine, autocommit=False, autoflush=False)


def get_sync_session():
    return _Session()


from app.models.job import AnalysisJob, KeywordJob, JobStatus
from app.models.crawl import CrawlJob, CrawlPage, CrawlLink
from app.models.snapshot import Snapshot
from app.services.crawler import crawl_single_page
from app.services.site_report import build_site_report
from app.services.pagespeed import fetch_pagespeed
from app.services.keyword_report import build_keyword_report
from app.services.cache import set_cached_site_job, set_cached_keyword_job
from app.services.site_crawl_engine import (
    discover_urls_from_sitemap,
    run_bfs_crawl,
    get_orphan_urls,
)
from app.models.indexability import IndexabilityJob, PageIssue
from app.services.indexability_engine import analyze_pages
from app.models.technical_seo import TechnicalSeoJob, TechnicalPageScore
from app.services.technical_seo_engine import analyze_crawl_pages


@celery_app.task(bind=True)
def run_site_analysis(self, job_id: int):
    """
    Site analizi: crawl + rapor, DB güncelle.
    job.single_page=True ise sadece verilen URL taranır (DB'den okunur).

    @param job_id AnalysisJob id
    """
    session = get_sync_session()
    try:
        job = session.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if not job:
            return
        job.status = JobStatus.RUNNING.value
        session.commit()
        import asyncio
        # Her zaman sadece verilen URL taranır; toplu sayfa taraması yok
        robots, pages = asyncio.run(crawl_single_page(job.site_url))
        report = build_site_report(job.site_url, robots, pages, single_page_mode=True)
        try:
            ps_result = asyncio.run(fetch_pagespeed(job.site_url))
            if ps_result:
                report["pagespeed"] = ps_result
        except Exception:
            pass
        job.result_json = report
        job.status = JobStatus.COMPLETED.value
        job.error_message = None
        session.commit()
        set_cached_site_job(job.site_url, job.id)
    except Exception as e:
        job = session.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if job:
            job.status = JobStatus.FAILED.value
            job.error_message = str(e)
            session.commit()
        raise
    finally:
        session.close()


@celery_app.task(
    bind=True,
    acks_late=True,
    retries=2,
    soft_time_limit=settings.crawl_task_timeout_seconds,
)
def run_site_crawl(self, job_id: int):
    """
    Site crawl: sitemap + BFS, sayfaları ve linkleri DB'ye yazar (MODULE A).

    @param job_id CrawlJob id
    """
    session = get_sync_session()
    try:
        job = session.query(CrawlJob).filter(CrawlJob.id == job_id).first()
        if not job:
            return
        if job.status in ("completed", "failed"):
            return
        settings = get_settings()
        job.status = "running"
        job.progress_current = 0
        job.progress_total = job.max_pages
        session.commit()

        import asyncio
        sitemap_urls, _ = asyncio.run(
            discover_urls_from_sitemap(
                job.site_url,
                job.respect_robots,
                max_urls=min(job.max_pages * 2, 50000),
            )
        )
        sitemap_set = set(sitemap_urls)
        if not sitemap_urls:
            from app.services.url_utils import normalize_root_url
            root = normalize_root_url(job.site_url)
            sitemap_urls = [root.rstrip("/") or root]

        results, links_out = asyncio.run(
            run_bfs_crawl(
                job.site_url,
                sitemap_urls,
                job.max_pages,
                job.max_depth,
                job.respect_robots,
                sitemap_set,
                settings.crawl_delay_seconds,
                settings.crawl_request_timeout,
            )
        )

        crawled_urls = {r.url for r in results} | {r.final_url for r in results if r.final_url}
        orphan_urls = get_orphan_urls(sitemap_urls, crawled_urls)

        index_to_page_id: dict[int, int] = {}
        for i, r in enumerate(results):
            page = CrawlPage(
                crawl_job_id=job_id,
                url=r.url,
                final_url=r.final_url,
                status_code=r.status_code,
                response_time_ms=r.response_time_ms,
                content_type=r.content_type,
                depth=r.depth,
                redirect_chain=r.redirect_chain,
                in_link_count=r.in_link_count,
                out_link_count=r.out_link_count,
                from_sitemap=r.from_sitemap,
                is_broken=r.is_broken,
                has_redirect_loop=r.has_redirect_loop,
                title=getattr(r, "title", None),
                canonical_url=getattr(r, "canonical_url", None),
                noindex=getattr(r, "noindex", False),
                nofollow=getattr(r, "nofollow", False),
                word_count=getattr(r, "word_count", None),
                meta_description=getattr(r, "meta_description", None),
            )
            session.add(page)
            session.flush()
            index_to_page_id[i] = page.id

        for src_idx, target_url in links_out:
            src_id = index_to_page_id.get(src_idx)
            if src_id is None:
                continue
            link = CrawlLink(
                crawl_job_id=job_id,
                source_page_id=src_id,
                target_url=target_url,
                link_type="internal",
            )
            session.add(link)

        job.total_crawled = len(results)
        job.total_broken = sum(1 for r in results if r.is_broken)
        job.total_orphans = len(orphan_urls)
        job.sitemap_urls = sitemap_urls
        job.progress_current = len(results)
        job.status = "completed"
        job.error_message = None
        for r in results:
            session.add(Snapshot(
                url=r.final_url or r.url,
                site_url=job.site_url,
                title=getattr(r, "title", None),
                meta_description=getattr(r, "meta_description", None),
                h1=getattr(r, "h1_first", None),
                canonical=getattr(r, "canonical_url", None),
                noindex=getattr(r, "noindex", False),
                status_code=r.status_code,
                word_count=getattr(r, "word_count", None),
                internal_links_count=r.in_link_count,
            ))
        session.commit()
    except Exception as e:
        job = session.query(CrawlJob).filter(CrawlJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(e)
            session.commit()
        raise
    finally:
        session.close()


@celery_app.task(bind=True)
def run_indexability(self, job_id: int):
    """
    Indexability analizi: crawl sayfalarını oku, sorunları hesapla, PageIssue yaz (MODULE B).
    """
    session = get_sync_session()
    try:
        job = session.query(IndexabilityJob).filter(IndexabilityJob.id == job_id).first()
        if not job:
            return
        if job.status in ("completed", "failed"):
            return
        job.status = "running"
        session.commit()

        crawl_job = session.query(CrawlJob).filter(CrawlJob.id == job.crawl_job_id).first()
        if not crawl_job:
            job.status = "failed"
            job.error_message = "Crawl job bulunamadı."
            session.commit()
            return

        pages = session.query(CrawlPage).filter(CrawlPage.crawl_job_id == job.crawl_job_id).all()
        pages_data = [
            {
                "url": p.url,
                "final_url": p.final_url,
                "title": p.title,
                "canonical_url": p.canonical_url,
                "noindex": p.noindex,
                "nofollow": p.nofollow,
            }
            for p in pages
        ]
        sitemap_urls = crawl_job.sitemap_urls or []
        issues = analyze_pages(pages_data, sitemap_urls)

        for issue in issues:
            pi = PageIssue(
                indexability_job_id=job_id,
                url=issue["url"],
                issue_type=issue["issue_type"],
                severity=issue["severity"],
                detail=issue.get("detail"),
                canonical_target=issue.get("canonical_target"),
                is_duplicate=issue.get("is_duplicate", False),
            )
            session.add(pi)
        job.status = "completed"
        job.error_message = None
        session.commit()
    except Exception as e:
        job = session.query(IndexabilityJob).filter(IndexabilityJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(e)
            session.commit()
        raise
    finally:
        session.close()


@celery_app.task(bind=True)
def run_technical_seo(self, job_id: int):
    """Technical SEO skorları: crawl sayfalarını oku, skorla, TechnicalPageScore yaz (MODULE C)."""
    session = get_sync_session()
    try:
        job = session.query(TechnicalSeoJob).filter(TechnicalSeoJob.id == job_id).first()
        if not job:
            return
        if job.status in ("completed", "failed"):
            return
        job.status = "running"
        session.commit()
        pages = session.query(CrawlPage).filter(CrawlPage.crawl_job_id == job.crawl_job_id).all()
        pages_data = [
            {
                "url": p.url,
                "final_url": p.final_url,
                "title": p.title,
                "meta_description": p.meta_description,
                "word_count": p.word_count,
                "in_link_count": p.in_link_count,
                "out_link_count": p.out_link_count,
            }
            for p in pages
        ]
        results = analyze_crawl_pages(pages_data)
        for res in results:
            session.add(TechnicalPageScore(
                technical_seo_job_id=job_id,
                url=res.url,
                score=res.score,
                issues=res.issues,
            ))
        job.status = "completed"
        job.error_message = None
        session.commit()
    except Exception as e:
        job = session.query(TechnicalSeoJob).filter(TechnicalSeoJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(e)
            session.commit()
        raise
    finally:
        session.close()


@celery_app.task(bind=True)
def run_keyword_analysis(self, job_id: int):
    """
    Anahtar kelime analizi: SERP ilk 100 + hedef domain eşlemesi + öneri.

    @param job_id KeywordJob id
    """
    session = get_sync_session()
    try:
        job = session.query(KeywordJob).filter(KeywordJob.id == job_id).first()
        if not job:
            return
        job.status = JobStatus.RUNNING.value
        session.commit()
        import asyncio
        result = asyncio.run(build_keyword_report(job.site_url, job.keywords))
        job.result_json = result
        job.status = JobStatus.COMPLETED.value
        job.error_message = None
        session.commit()
        set_cached_keyword_job(job.site_url, tuple(job.keywords), job.id)
    except Exception as e:
        job = session.query(KeywordJob).filter(KeywordJob.id == job_id).first()
        if job:
            job.status = JobStatus.FAILED.value
            job.error_message = str(e)
            session.commit()
        raise
    finally:
        session.close()
