import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import settings


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=0.2, max=2))
def get_stock(sku: str, store_id: str) -> dict:
    """Live inventory lookup for a SKU at a specific store."""
    r = httpx.get(
        f"{settings.tools_server_url}/inventory",
        params={"sku": sku, "store_id": store_id},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=0.2, max=2))
def nearest_stores(zip_code: str, radius_km: int = 25) -> dict:
    r = httpx.get(
        f"{settings.tools_server_url}/stores/nearest",
        params={"zip": zip_code, "radius_km": radius_km},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()


def restock_eta(sku: str, store_id: str) -> dict:
    r = httpx.get(
        f"{settings.tools_server_url}/inventory/restock",
        params={"sku": sku, "store_id": store_id},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()
