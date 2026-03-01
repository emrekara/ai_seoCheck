"""
Semantic anlamlılık: sentence-transformers ile snippet–keyword benzerliği.

Model tek sefer yüklenir (singleton). Keyword embedding istek/analiz içinde cache'lenir;
aynı keyword tüm snippet'ler için bir kez encode edilir.
Harici API kullanılmaz.
"""
from __future__ import annotations

import math
from typing import Any

MODEL_NAME = "all-MiniLM-L6-v2"
SEMANTIC_HIGH = 0.75
SEMANTIC_MEDIUM = 0.55


def _get_model() -> Any:
    """Modeli tek sefer yükler (singleton)."""
    if _get_model._model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _get_model._model = SentenceTransformer(MODEL_NAME)
        except Exception:
            _get_model._model = False
    return _get_model._model if _get_model._model else None


_get_model._model = None


def expand_keyword(keyword: str) -> str:
    """
    Anahtar kelimeyi niyet ifadesine dönüştürür; embedding için kullanılır.

    @param keyword Anahtar kelime veya kelime grubu
    @return Genişletilmiş cümle (örn. "Bu metin X hizmetini anlatıyor.")
    """
    if not (keyword and keyword.strip()):
        return "Bu metin konuyu anlatıyor."
    kw = keyword.strip()
    return f"Bu metin {kw} hizmetini anlatıyor."


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """İki vektör arası kosinüs benzerliği (0–1 aralığına normalize)."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    sim = dot / (na * nb)
    return max(0.0, min(1.0, (sim + 1.0) / 2.0))


def _score_to_level(score: float) -> str:
    """semantic_score -> semantic_level (high | medium | low)."""
    if score > SEMANTIC_HIGH:
        return "high"
    if score >= SEMANTIC_MEDIUM:
        return "medium"
    return "low"


def semantic_similarity(
    keyword: str,
    snippet: str,
    keyword_embedding_cache: dict[str, list[float]] | None = None,
) -> dict:
    """
    Genişletilmiş keyword ile snippet arasında semantic benzerlik hesaplar.
    Keyword embedding cache'den alınır veya bir kez encode edilip cache'e yazılır.

    @param keyword Anahtar kelime (expand_keyword ile cümleye çevrilir)
    @param snippet Kelimenin geçtiği bağlam metni
    @param keyword_embedding_cache Aynı analizde keyword embedding'leri; None ise cache kullanılmaz
    @return {"semantic_score": float, "semantic_level": "high"|"medium"|"low"}
    """
    out: dict = {"semantic_score": 0.5, "semantic_level": "medium"}
    cache = keyword_embedding_cache if keyword_embedding_cache is not None else {}
    model = _get_model()
    if model is None:
        return out
    try:
        expanded = expand_keyword(keyword)
        if not snippet or not snippet.strip():
            return out
        texts_snippet = [snippet.strip()]
        key_cache = (keyword or "").strip()
        if key_cache in cache:
            kw_emb = cache[key_cache]
        else:
            kw_emb = model.encode([expanded], convert_to_numpy=True)
            kw_emb = kw_emb[0].tolist()
            cache[key_cache] = kw_emb
        snip_emb = model.encode(texts_snippet, convert_to_numpy=True)[0].tolist()
        score = _cosine_similarity(kw_emb, snip_emb)
        out["semantic_score"] = round(score, 4)
        out["semantic_level"] = _score_to_level(score)
    except Exception:
        pass
    return out
