"""
Semantic search backbone.

Uses Gemini's embedding model (text-embedding-004) since GEMINI_API_KEY is
already required for the assistant. If VOYAGE_API_KEY happens to be set
instead, that's used. Without either, this falls back to a small
deterministic hashing embedding so search still works out of the box while
you're vibe-coding - swap it out once you're ready to add a real key.
"""
import os
import math
import hashlib
from typing import List

import httpx

from app.config import settings

VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY", "")
VOYAGE_URL = "https://api.voyageai.com/v1/embeddings"
GEMINI_EMBED_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent"
FALLBACK_DIM = 256


def _fallback_embedding(text: str) -> List[float]:
    """Deterministic bag-of-hashed-tokens vector. Good enough for demo
    semantic search; not a substitute for a real embedding model."""
    vec = [0.0] * FALLBACK_DIM
    for token in text.lower().split():
        h = int(hashlib.md5(token.encode()).hexdigest(), 16)
        vec[h % FALLBACK_DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _gemini_embedding(text: str) -> List[float]:
    url = GEMINI_EMBED_URL.format(model=settings.GEMINI_EMBED_MODEL)
    resp = httpx.post(
        url,
        params={"key": settings.GEMINI_API_KEY},
        json={"content": {"parts": [{"text": text}]}},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["embedding"]["values"]


def get_embedding(text: str) -> List[float]:
    if settings.GEMINI_API_KEY:
        try:
            return _gemini_embedding(text)
        except Exception:
            pass  # fall through if the API call fails
    if VOYAGE_API_KEY:
        try:
            resp = httpx.post(
                VOYAGE_URL,
                headers={"Authorization": f"Bearer {VOYAGE_API_KEY}"},
                json={"input": [text], "model": "voyage-3-lite"},
                timeout=15,
            )
            resp.raise_for_status()
            return resp.json()["data"][0]["embedding"]
        except Exception:
            pass
    return _fallback_embedding(text)


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if len(a) != len(b):
        # Different dims (e.g. mixed real/fallback vectors) - no match.
        return -1.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a)) or 1.0
    norm_b = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (norm_a * norm_b)


def vector_to_str(vec: List[float]) -> str:
    return ",".join(f"{v:.6f}" for v in vec)


def str_to_vector(s: str) -> List[float]:
    return [float(x) for x in s.split(",")] if s else []
