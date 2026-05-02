import os

import httpx

TOOLS_URL = os.environ.get("TOOLS_SERVER_URL", "http://localhost:8080")


def find_slots(listing_id: str, date_from: str, date_to: str) -> dict:
    r = httpx.get(
        f"{TOOLS_URL}/tours/slots",
        params={"listing_id": listing_id, "from": date_from, "to": date_to},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()


def book_tour(listing_id: str, slot_iso: str, user_email: str) -> dict:
    r = httpx.post(
        f"{TOOLS_URL}/tours/book",
        json={"listing_id": listing_id, "slot": slot_iso, "user_email": user_email},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()
