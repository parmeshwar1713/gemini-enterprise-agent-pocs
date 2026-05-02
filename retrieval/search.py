from __future__ import annotations

import os

from dotenv import load_dotenv

from .local_index import search_local
from .vector_search import search_vertex_vector_search


def search_domain(domain: str, query: str, top_k: int = 6) -> dict:
    load_dotenv(".env")
    backend = os.environ.get("RETRIEVAL_BACKEND", "local").strip().lower()
    if backend in {"vertex", "vector_search", "vertex_vector_search"}:
        return search_vertex_vector_search(domain, query, top_k)
    return search_local(domain, query, top_k)

