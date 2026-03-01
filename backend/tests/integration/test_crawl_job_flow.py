"""
Integration test: Crawl job akışı — POST /api/crawl/site, GET polling, mock HTTP.
"""
import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_crawl_post_returns_202_and_job_id(client):
    """POST /api/crawl/site returns 202 and job_id."""
    with patch("app.worker.run_site_crawl") as mock_delay:
        mock_delay.delay = lambda job_id: None
        resp = client.post(
            "/api/crawl/site",
            json={"site_url": "https://example.com", "max_pages": 10, "max_depth": 2},
        )
    assert resp.status_code == 202
    data = resp.json()
    assert "job_id" in data
    assert data["status"] in ("pending", "running")


def test_crawl_get_returns_job_status(client):
    """GET /api/crawl/site/{id} returns job status (404 if unknown)."""
    resp = client.get("/api/crawl/site/999999")
    assert resp.status_code == 404
