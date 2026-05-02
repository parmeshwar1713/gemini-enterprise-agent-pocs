from retrieval.search import search_domain


def rag_search_docs(query: str, jurisdiction: str = "", top_k: int = 6) -> dict:
    """Search legal/HOA/lease docs in the PropTech retrieval index.

    Returns chunks with source, title, snippet, and score. Agent must cite
    [source:title].
    """
    result = search_domain("proptech", query, top_k)
    result["jurisdiction"] = jurisdiction or "unspecified"
    return result
