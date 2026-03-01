"""
Unit test: URL normalizasyonu (url_utils).
"""
import pytest
from app.services.url_utils import normalize_domain, normalize_root_url, is_same_domain


def test_normalize_domain():
    assert normalize_domain("https://www.example.com/path") == "example.com"
    assert normalize_domain("https://example.com") == "example.com"
    assert normalize_domain("http://WWW.Example.COM") == "example.com"
    assert normalize_domain("example.com") == "example.com"


def test_normalize_root_url():
    assert normalize_root_url("https://www.example.com") == "https://example.com/"
    assert normalize_root_url("example.com") == "https://example.com/"
    assert normalize_root_url("  https://example.com/tr  ") == "https://example.com/"


def test_is_same_domain():
    assert is_same_domain("https://example.com/page", "example.com") is True
    assert is_same_domain("https://www.example.com/a", "https://example.com") is True
    assert is_same_domain("https://other.com", "example.com") is False
