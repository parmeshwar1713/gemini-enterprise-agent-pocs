from retrieval.search import search_domain


def rag_search_sop(query: str, asset_class: str = "", top_k: int = 6) -> dict:
    """Search SOPs / manuals / MOC docs in the manufacturing retrieval index."""
    text = f"{asset_class} {query}".strip() if asset_class else query
    return search_domain("manufacturing", text, top_k)
