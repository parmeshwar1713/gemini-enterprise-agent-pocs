import os

import httpx

TOOLS_URL = os.environ.get("TOOLS_SERVER_URL", "http://localhost:8080")


def lookup_parts(part_numbers: list[str]) -> dict:
    r = httpx.post(
        f"{TOOLS_URL}/parts/lookup",
        json={"part_numbers": part_numbers},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()


def create_workorder_draft(
    asset: str, summary: str, parts: list[str], priority: str = "normal"
) -> dict:
    """Create a CMMS work-order DRAFT. Always draft — human must approve."""
    r = httpx.post(
        f"{TOOLS_URL}/workorders/draft",
        json={"asset": asset, "summary": summary, "parts": parts, "priority": priority},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()
