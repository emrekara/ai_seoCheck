"""
Unit test: robots.txt parse (sitemap satırları).
"""
import pytest
from unittest.mock import AsyncMock, patch
from app.services.crawler import fetch_robots


@pytest.mark.asyncio
async def test_fetch_robots_extracts_sitemap_urls():
    body = "User-agent: *\nDisallow: /admin\nSitemap: https://example.com/sitemap.xml\nSitemap: https://example.com/sitemap2.xml"
    with patch("httpx.AsyncClient") as mock_client:
        mock_get = AsyncMock()
        mock_get.status_code = 200
        mock_get.text = body
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_get)
        result = await fetch_robots("https://example.com/")
    assert len(result.sitemap_urls) == 2
    assert "https://example.com/sitemap.xml" in result.sitemap_urls
    assert "https://example.com/sitemap2.xml" in result.sitemap_urls
