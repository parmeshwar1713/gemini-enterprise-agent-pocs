from typing import Any

from retrieval.search import search_domain


def rag_search_catalog(query: str, top_k: int = 6) -> dict[str, Any]:
    """Semantic search over the product catalog retrieval index.

    Returns chunks with SKU, title, snippet, score. The agent must cite
    results as [sku:title].
    """
    return search_domain("retail", query, top_k)
