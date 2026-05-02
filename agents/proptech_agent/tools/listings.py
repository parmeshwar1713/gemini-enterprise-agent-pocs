import os

import httpx

TOOLS_URL = os.environ.get("TOOLS_SERVER_URL", "http://localhost:8080")


def search_listings(
    city: str = "",
    min_beds: int = 0,
    max_price_cents: int = 0,
    query: str = "",
    limit: int = 10,
) -> dict:
    """Hybrid geo + semantic search over the listings index."""
    r = httpx.get(
        f"{TOOLS_URL}/listings/search",
        params={
            "city": city,
            "min_beds": min_beds,
            "max_price_cents": max_price_cents,
            "q": query,
            "limit": limit,
        },
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()


def compare_listings(listing_ids: list[str]) -> dict:
    r = httpx.post(
        f"{TOOLS_URL}/listings/compare",
        json={"ids": listing_ids},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()
