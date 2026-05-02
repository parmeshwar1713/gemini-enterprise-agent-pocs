import httpx

from ..config import settings


def get_promotions(sku: str, loyalty_tier: str = "standard") -> dict:
    r = httpx.get(
        f"{settings.tools_server_url}/promotions",
        params={"sku": sku, "tier": loyalty_tier},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()


def compute_final_price(
    base_price_cents: int,
    promotions: list[dict],
    loyalty_tier: str = "standard",
) -> dict:
    """Deterministic price computation. Agent should call via Code Execution
    to show its work; this is the canonical reference impl used in tests.
    """
    price = base_price_cents
    applied = []
    for promo in sorted(promotions, key=lambda p: p.get("priority", 100)):
        if promo["type"] == "percent_off":
            delta = int(price * promo["value"] / 100)
        elif promo["type"] == "amount_off":
            delta = int(promo["value"])
        else:
            continue
        price = max(0, price - delta)
        applied.append({"id": promo["id"], "delta_cents": delta})
    return {
        "base_cents": base_price_cents,
        "applied": applied,
        "final_cents": price,
        "tier": loyalty_tier,
    }
