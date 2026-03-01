"""
Unit test: semantic_consistency hesaplama (_compute_semantic_consistency).
"""
import pytest
from app.services.page_keyword_analyzer import _compute_semantic_consistency


def _ctx(placement: str, semantic_score: float | None, semantic_skipped: bool | None = None) -> dict:
    m: dict = {"reason": "x", "rule_level": "yüksek"}
    if semantic_score is not None:
        m["semantic_score"] = semantic_score
    if semantic_skipped is not None:
        m["semantic_skipped"] = semantic_skipped
    return {"snippet": "x", "meaningful": m}


def test_returns_none_when_fewer_than_two_valid_scores():
    contexts = {
        "title": _ctx("title", 0.7),
    }
    assert _compute_semantic_consistency(contexts) is None


def test_excludes_skipped_placements():
    contexts = {
        "title": _ctx("title", 0.8, semantic_skipped=False),
        "h1": _ctx("h1", 0.5, semantic_skipped=True),
    }
    assert _compute_semantic_consistency(contexts) is None


def test_excludes_missing_semantic_score():
    contexts = {
        "title": _ctx("title", 0.8),
        "h1": {"snippet": "x", "meaningful": {"reason": "y", "rule_level": "orta"}},
    }
    assert _compute_semantic_consistency(contexts) is None


def test_computes_consistency_with_two_valid_scores():
    contexts = {
        "title": _ctx("title", 0.80),
        "body": _ctx("body", 0.70),
    }
    out = _compute_semantic_consistency(contexts)
    assert out is not None
    assert out["spread"] == 0.10
    assert out["consistency_level"] == "high"
    assert "reason" in out
    assert "Title" in out["reason"] and "İçerik" in out["reason"]


def test_medium_consistency_spread():
    contexts = {
        "title": _ctx("title", 0.80),
        "body": _ctx("body", 0.55),
    }
    out = _compute_semantic_consistency(contexts)
    assert out is not None
    assert 0.15 < out["spread"] <= 0.30
    assert out["consistency_level"] == "medium"


def test_low_consistency_spread():
    contexts = {
        "title": _ctx("title", 0.90),
        "body": _ctx("body", 0.45),
    }
    out = _compute_semantic_consistency(contexts)
    assert out is not None
    assert out["spread"] > 0.30
    assert out["consistency_level"] == "low"


def test_meta_excluded_from_consistency():
    contexts = {
        "title": _ctx("title", 0.7),
        "meta": _ctx("meta", 0.3),
        "body": _ctx("body", 0.68),
    }
    out = _compute_semantic_consistency(contexts)
    assert out is not None
    assert out["spread"] == pytest.approx(0.02, abs=0.01)
    assert out["consistency_level"] == "high"
