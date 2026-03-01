"""
Unit test: Sitemap XML parse (urlset ve sitemap index).
"""
import pytest
from app.services.crawler import _extract_urls_from_sitemap_xml


def test_extract_urls_from_sitemap_urlset():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://example.com/page1</loc></url>
      <url><loc>https://example.com/page2</loc></url>
    </urlset>"""
    urls = _extract_urls_from_sitemap_xml(xml, "https://example.com/")
    assert len(urls) == 2
    assert "https://example.com/page1" in urls
    assert "https://example.com/page2" in urls


def test_extract_urls_from_sitemap_index():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <sitemap><loc>https://example.com/sitemap1.xml</loc></sitemap>
      <sitemap><loc>https://example.com/sitemap2.xml</loc></sitemap>
    </sitemapindex>"""
    urls = _extract_urls_from_sitemap_xml(xml, "https://example.com/")
    assert len(urls) == 2
    assert "https://example.com/sitemap1.xml" in urls
