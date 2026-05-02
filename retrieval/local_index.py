from __future__ import annotations

import json
import math
import os
from functools import lru_cache
from importlib import resources
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from .embeddings import embed_text

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INDEX_DIR = ROOT / "build" / "vector_index"


def _index_dir() -> Path:
    configured = Path(os.environ.get("LOCAL_VECTOR_INDEX_DIR", str(DEFAULT_INDEX_DIR)))
    if configured.exists():
        return configured
    try:
        return Path(str(resources.files("geap_vector_index")))
    except ModuleNotFoundError:
        return configured


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0 or nb == 0 else dot / (na * nb)


@lru_cache(maxsize=8)
def load_index(domain: str) -> list[dict[str, Any]]:
    path = _index_dir() / f"{domain}.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def search_local(domain: str, query: str, top_k: int = 6) -> dict[str, Any]:
    load_dotenv(".env")
    records = load_index(domain)
    if not records:
        return {
            "results": [],
            "error": f"Local vector index missing for {domain}. Run `make knowledge`.",
        }
    query_embedding = embed_text(query)
    ranked = sorted(
        records,
        key=lambda record: _cosine(query_embedding, record["embedding"]),
        reverse=True,
    )[:top_k]
    return {
        "results": [
            {
                "id": record["id"],
                "title": record.get("title"),
                "source": record.get("source"),
                "snippet": record.get("text"),
                "score": round(_cosine(query_embedding, record["embedding"]), 4),
                **record.get("metadata", {}),
            }
            for record in ranked
        ],
        "backend": "local_genai_vector_index",
    }
