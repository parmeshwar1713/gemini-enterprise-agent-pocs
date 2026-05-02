from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

_STOCK: dict[tuple[str, str], int] = {
    ("8842-RED", "042"): 12,
    ("8842-RED", "017"): 0,
    ("8842-RED", "091"): 7,
    ("8842-RED", "055"): 15,
    ("FLEECE-M-NVY", "042"): 8,
    ("FLEECE-M-NVY", "017"): 3,
    ("FLEECE-M-NVY", "055"): 12,
    ("PANTS-32-32-KHK", "042"): 5,
    ("PANTS-32-32-KHK", "055"): 18,
    ("BPACK-45L-GRY", "042"): 3,
    ("BPACK-45L-GRY", "091"): 6,
    ("BPACK-45L-GRY", "055"): 9,
    ("TENT-2P-ORAN", "042"): 2,
    ("TENT-2P-ORAN", "091"): 4,
    ("HEADLMP-350", "042"): 22,
    ("HEADLMP-350", "017"): 15,
    ("SOCK-MRN-W-M", "042"): 40,
    ("SOCK-MRN-W-M", "017"): 28,
    ("SOCK-MRN-W-M", "091"): 50,
    ("AIR-MAX-270-M11", "042"): 6,
    ("AIR-MAX-270-M11", "091"): 10,
    ("ULTRA-BOOST-M10", "042"): 4,
    ("ULTRA-BOOST-M10", "017"): 2,
    ("ULTRA-BOOST-M10", "055"): 6,
    ("TRAIL-SHOE-W9", "042"): 7,
    ("TRAIL-SHOE-W9", "017"): 5,
    ("TRAIL-SHOE-W9", "055"): 8,
    ("WATCH-GPS-BLK", "042"): 2,
    ("WATCH-GPS-BLK", "017"): 1,
    ("WATCH-GPS-BLK", "055"): 3,
    ("CAS-IP15-BLK", "042"): 35,
    ("CAS-IP15-BLK", "017"): 12,
    ("CAS-IP15-BLK", "055"): 22,
    ("CAS-IP15-CLR", "042"): 18,
    ("CAS-IP15-CLR", "017"): 8,
    ("CAS-IP15-CLR", "055"): 16,
    ("PUFFER-W-BLCK", "042"): 9,
    ("PUFFER-W-BLCK", "091"): 14,
    ("PUFFER-W-BLCK", "055"): 11,
    ("YOGA-MAT-PRP", "042"): 11,
    ("YOGA-MAT-PRP", "017"): 6,
    ("YOGA-MAT-PRP", "055"): 8,
    ("BOTTLE-32-BLU", "042"): 30,
    ("BOTTLE-32-BLU", "017"): 20,
    ("BOTTLE-32-BLU", "091"): 45,
    ("BOTTLE-32-BLU", "055"): 35,
    ("KAYAK-10-BLU", "091"): 3,
    ("KAYAK-10-BLU", "055"): 2,
    ("COOLER-45-WHT", "042"): 6,
    ("COOLER-45-WHT", "091"): 9,
    ("GRILL-CAMP-2B", "055"): 4,
    ("GRILL-CAMP-2B", "031"): 2,
    ("BIKE-HLM-M-BLK", "017"): 18,
    ("BIKE-HLM-M-BLK", "073"): 10,
    ("RAIN-PANTS-W-M", "042"): 7,
    ("RAIN-PANTS-W-M", "055"): 5,
    ("TREK-POLES-ALU", "042"): 12,
    ("TREK-POLES-ALU", "091"): 8,
    ("SLEEP-BAG-20F", "055"): 5,
    ("SLEEP-BAG-20F", "091"): 4,
    ("CAMP-CHAIR-GRN", "042"): 16,
    ("CAMP-CHAIR-GRN", "031"): 11,
}

_STORES = [
    {"id": "042", "name": "Boston Back Bay", "zip": "02115", "lat": 42.347, "lng": -71.082},
    {"id": "017", "name": "Cambridge Harvard Sq", "zip": "02138", "lat": 42.373, "lng": -71.119},
    {"id": "091", "name": "Somerville Assembly Row", "zip": "02145", "lat": 42.394, "lng": -71.077},
    {"id": "055", "name": "Natick Mall", "zip": "01760", "lat": 42.296, "lng": -71.374},
    {"id": "073", "name": "Chestnut Hill Mall", "zip": "02467", "lat": 42.321, "lng": -71.168},
    {"id": "031", "name": "South Shore Plaza", "zip": "02184", "lat": 42.197, "lng": -71.001},
]

_PROMOS: dict[str, list[dict[str, Any]]] = {
    "8842-RED": [
        {"id": "SUMMER10", "type": "percent_off", "value": 10, "priority": 10},
        {"id": "GOLD5", "type": "percent_off", "value": 5, "priority": 20, "tier": "gold"},
    ],
    "PUFFER-W-BLCK": [
        {"id": "FALL20", "type": "percent_off", "value": 20, "priority": 5},
        {"id": "GOLD10", "type": "percent_off", "value": 10, "priority": 15, "tier": "gold"},
        {"id": "PLAT15", "type": "percent_off", "value": 15, "priority": 10, "tier": "platinum"},
    ],
    "HOKA-CLIFTON-9": [{"id": "RUN15", "type": "percent_off", "value": 15, "priority": 10}],
    "ULTRA-BOOST-M10": [
        {"id": "BACK2SCHOOL10", "type": "percent_off", "value": 10, "priority": 20},
        {"id": "GOLD10", "type": "percent_off", "value": 10, "priority": 15, "tier": "gold"},
    ],
    "WATCH-GPS-BLK": [
        {"id": "TECH30", "type": "amount_off", "value": 3000, "priority": 5},
        {"id": "GOLD5PCT", "type": "percent_off", "value": 5, "priority": 10, "tier": "gold"},
    ],
    "KAYAK-10-BLU": [
        {"id": "PADDLE10", "type": "percent_off", "value": 10, "priority": 10},
    ],
    "COOLER-45-WHT": [
        {"id": "TAILGATE15", "type": "percent_off", "value": 15, "priority": 10},
    ],
    "SLEEP-BAG-20F": [
        {"id": "CAMP20", "type": "percent_off", "value": 20, "priority": 5},
        {"id": "GOLD5", "type": "percent_off", "value": 5, "priority": 20, "tier": "gold"},
    ],
}


def _stock_payload(sku: str, store_id: str) -> dict[str, Any]:
    qty = _STOCK.get((sku, store_id))
    if qty is None:
        raise KeyError("unknown sku/store pair")
    bucket = "in_stock" if qty > 5 else "low" if qty > 0 else "out"
    return {"sku": sku, "store_id": store_id, "qty": qty, "bucket": bucket}


def _json_error(message: str, status_code: int = 400) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status_code)


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def get_stock(sku: str, store_id: str) -> dict[str, Any]:
        """Live inventory lookup for a SKU at a specific store."""
        return _stock_payload(sku, store_id)

    @mcp.tool()
    async def nearest_stores(zip_code: str, radius_km: int = 25) -> dict[str, Any]:
        """Return nearby stores for a ZIP code prefix."""
        return {"stores": [s for s in _STORES if s["zip"].startswith(zip_code[:3])], "radius_km": radius_km}

    @mcp.tool()
    async def restock_eta(sku: str, store_id: str) -> dict[str, Any]:
        """Return a deterministic restock ETA for demo inventory."""
        days = 4 if sku.startswith("8842") else 7 if sku.startswith("WATCH") else 3
        return {"sku": sku, "store_id": store_id, "eta": (date.today() + timedelta(days=days)).isoformat()}

    @mcp.tool()
    async def get_promotions(sku: str, loyalty_tier: str = "standard") -> dict[str, Any]:
        """Return promotions for a SKU and loyalty tier."""
        promos = [p for p in _PROMOS.get(sku, []) if "tier" not in p or p["tier"] == loyalty_tier]
        return {"sku": sku, "tier": loyalty_tier, "promotions": promos}

    @mcp.custom_route("/inventory", methods=["GET"])
    async def http_inventory(request: Request):
        sku = request.query_params.get("sku", "")
        store_id = request.query_params.get("store_id", "")
        try:
            return JSONResponse(_stock_payload(sku, store_id))
        except KeyError:
            return _json_error("unknown sku/store pair", 404)

    @mcp.custom_route("/inventory/restock", methods=["GET"])
    async def http_restock(request: Request):
        return JSONResponse(await restock_eta(request.query_params.get("sku", ""), request.query_params.get("store_id", "")))

    @mcp.custom_route("/stores/nearest", methods=["GET"])
    async def http_nearest(request: Request):
        radius = int(request.query_params.get("radius_km", "25"))
        return JSONResponse(await nearest_stores(request.query_params.get("zip", ""), radius))

    @mcp.custom_route("/stores", methods=["GET"])
    async def http_stores(_: Request):
        return JSONResponse({"stores": _STORES})

    @mcp.custom_route("/promotions", methods=["GET"])
    async def http_promotions(request: Request):
        return JSONResponse(
            await get_promotions(
                request.query_params.get("sku", ""),
                request.query_params.get("tier", "standard"),
            )
        )
