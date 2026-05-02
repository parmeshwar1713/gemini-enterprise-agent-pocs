from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

_LISTINGS = [
    {"id": "L-1001", "address": "12 Beacon St #4, Boston MA 02108", "city": "Boston", "neighborhood": "Beacon Hill", "beds": 2, "baths": 2, "sqft": 1050, "price_cents": 89500000, "type": "condo", "year_built": 1895, "parking": True, "hoa_monthly_cents": 75000, "summary": "Renovated Beacon Hill 2BR with city views, exposed brick, and deeded parking."},
    {"id": "L-1002", "address": "47 Newbury St #6, Boston MA 02116", "city": "Boston", "neighborhood": "Back Bay", "beds": 1, "baths": 1, "sqft": 720, "price_cents": 64900000, "type": "condo", "year_built": 1910, "parking": False, "hoa_monthly_cents": 57500, "summary": "Newbury St 1BR loft, exposed brick, walk to T and Copley."},
    {"id": "L-1003", "address": "200 Memorial Dr #18B, Cambridge MA 02139", "city": "Cambridge", "neighborhood": "Cambridgeport", "beds": 3, "baths": 2, "sqft": 1450, "price_cents": 134000000, "type": "condo", "year_built": 1988, "parking": True, "hoa_monthly_cents": 92500, "summary": "Charles River 3BR with panoramic views, full amenities, and garage parking."},
    {"id": "L-1004", "address": "88 Tremont St #12A, Boston MA 02108", "city": "Boston", "neighborhood": "Beacon Hill", "beds": 2, "baths": 1, "sqft": 900, "price_cents": 77500000, "type": "condo", "year_built": 1880, "parking": False, "hoa_monthly_cents": 68000, "summary": "Classic Beacon Hill 2BR with original hardwood floors and private deck."},
    {"id": "L-1005", "address": "340 Commonwealth Ave #8C, Boston MA 02115", "city": "Boston", "neighborhood": "Back Bay", "beds": 3, "baths": 2, "sqft": 1600, "price_cents": 159500000, "type": "condo", "year_built": 1902, "parking": True, "hoa_monthly_cents": 110000, "summary": "Grand Commonwealth Ave 3BR in landmark brownstone with fireplace and roof deck access."},
    {"id": "L-1006", "address": "22 Union Park #3, Boston MA 02118", "city": "Boston", "neighborhood": "South End", "beds": 2, "baths": 2, "sqft": 1100, "price_cents": 94900000, "type": "condo", "year_built": 1875, "parking": False, "hoa_monthly_cents": 62500, "summary": "South End 2BR on quiet brick street, chef's kitchen, in-unit laundry."},
    {"id": "L-1007", "address": "1 Seaport Blvd #28F, Boston MA 02210", "city": "Boston", "neighborhood": "Seaport", "beds": 2, "baths": 2, "sqft": 1200, "price_cents": 148000000, "type": "condo", "year_built": 2019, "parking": True, "hoa_monthly_cents": 135000, "summary": "Luxury Seaport 2BR with harbor views, concierge, pool, and two parking spaces."},
    {"id": "L-1008", "address": "45 Ellery St #2, Cambridge MA 02138", "city": "Cambridge", "neighborhood": "Harvard Square", "beds": 2, "baths": 1, "sqft": 950, "price_cents": 82000000, "type": "condo", "year_built": 1920, "parking": False, "hoa_monthly_cents": 45000, "summary": "Harvard Square 2BR with vintage character, steps to T and restaurants."},
    {"id": "L-1009", "address": "500 Boylston St #14D, Boston MA 02116", "city": "Boston", "neighborhood": "Back Bay", "beds": 1, "baths": 1, "sqft": 680, "price_cents": 59900000, "type": "condo", "year_built": 1990, "parking": False, "hoa_monthly_cents": 52000, "summary": "Back Bay 1BR in full-service building with 24hr concierge and fitness center."},
    {"id": "L-1010", "address": "77 Fayerweather St, Cambridge MA 02138", "city": "Cambridge", "neighborhood": "Agassiz", "beds": 4, "baths": 3, "sqft": 2200, "price_cents": 185000000, "type": "single_family", "year_built": 1910, "parking": True, "hoa_monthly_cents": 0, "summary": "Craftsman single-family in Cambridge with large yard, updated kitchen, detached garage."},
    {"id": "L-1011", "address": "14 E Newton St #1, Boston MA 02118", "city": "Boston", "neighborhood": "South End", "beds": 1, "baths": 1, "sqft": 640, "price_cents": 54900000, "type": "condo", "year_built": 1890, "parking": False, "hoa_monthly_cents": 38000, "summary": "South End 1BR garden-level condo, private patio, updated bath, pet-friendly building."},
    {"id": "L-1012", "address": "101 Seaport Blvd #5B, Boston MA 02210", "city": "Boston", "neighborhood": "Seaport", "beds": 3, "baths": 3, "sqft": 1750, "price_cents": 229000000, "type": "condo", "year_built": 2022, "parking": True, "hoa_monthly_cents": 195000, "summary": "Brand-new Seaport 3BR penthouse-level with floor-to-ceiling harbor views and private terrace."},
    {"id": "L-1013", "address": "9 Webster Ave #2, Somerville MA 02143", "city": "Somerville", "neighborhood": "Union Square", "beds": 2, "baths": 2, "sqft": 980, "price_cents": 76500000, "type": "condo", "year_built": 2016, "parking": True, "hoa_monthly_cents": 41000, "summary": "Union Square 2BR near Green Line extension, private balcony, garage parking, and energy-efficient systems."},
    {"id": "L-1014", "address": "33 Centre St #5, Brookline MA 02446", "city": "Brookline", "neighborhood": "Coolidge Corner", "beds": 2, "baths": 1, "sqft": 910, "price_cents": 84900000, "type": "condo", "year_built": 1925, "parking": False, "hoa_monthly_cents": 49500, "summary": "Coolidge Corner 2BR with renovated kitchen, high ceilings, and quick access to shops and the C Line."},
    {"id": "L-1015", "address": "18 Walnut Park #1, Newton MA 02458", "city": "Newton", "neighborhood": "Newton Corner", "beds": 3, "baths": 2, "sqft": 1550, "price_cents": 112500000, "type": "townhome", "year_built": 2008, "parking": True, "hoa_monthly_cents": 65000, "summary": "Newton Corner 3BR townhome with attached garage, finished lower level, and easy Mass Pike access."},
    {"id": "L-1016", "address": "25 Third St #PH2, Cambridge MA 02141", "city": "Cambridge", "neighborhood": "Kendall Square", "beds": 2, "baths": 2, "sqft": 1280, "price_cents": 146500000, "type": "condo", "year_built": 2020, "parking": True, "hoa_monthly_cents": 98000, "summary": "Kendall Square penthouse 2BR with skyline views, private terrace, concierge, and one garage space."},
]


def _search(
    city: str = "",
    min_beds: int = 0,
    max_price_cents: int = 0,
    query: str = "",
    limit: int = 10,
    neighborhood: str = "",
    listing_type: str = "",
) -> dict[str, Any]:
    out = []
    for listing in _LISTINGS:
        if city and city.lower() != listing["city"].lower():
            continue
        if neighborhood and neighborhood.lower() not in listing.get("neighborhood", "").lower():
            continue
        if min_beds and listing["beds"] < min_beds:
            continue
        if max_price_cents and listing["price_cents"] > max_price_cents:
            continue
        if listing_type and listing_type.lower() != listing.get("type", "").lower():
            continue
        if query and query.lower() not in (listing["summary"] + listing["address"]).lower():
            continue
        out.append(listing)
    return {"results": out[:limit]}


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def search_listings(
        city: str = "",
        min_beds: int = 0,
        max_price_cents: int = 0,
        query: str = "",
        limit: int = 10,
    ) -> dict[str, Any]:
        """Hybrid geo and semantic listing search."""
        return _search(city, min_beds, max_price_cents, query, limit)

    @mcp.tool()
    async def compare_listings(listing_ids: list[str]) -> dict[str, Any]:
        """Compare listing records by id."""
        return {"rows": [listing for listing in _LISTINGS if listing["id"] in listing_ids]}

    @mcp.tool()
    async def find_slots(listing_id: str, date_from: str, date_to: str) -> dict[str, Any]:
        """Return available tour slots for a listing."""
        base = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        slots = [(base + timedelta(days=d, hours=h)).isoformat() for d in (1, 2, 3, 5) for h in (9, 11, 14, 16)]
        return {"listing_id": listing_id, "date_from": date_from, "date_to": date_to, "slots": slots}

    @mcp.tool()
    async def book_tour(listing_id: str, slot_iso: str, user_email: str) -> dict[str, Any]:
        """Book a property tour."""
        return {
            "confirmation_id": f"TOUR-{uuid.uuid4().hex[:8].upper()}",
            "listing_id": listing_id,
            "slot": slot_iso,
            "user_email": user_email,
            "agent_contact": "agent.smith@acmerealty.com",
            "meeting_link": "https://meet.acmerealty.com/tour",
        }

    @mcp.custom_route("/listings/search", methods=["GET"])
    async def http_search(request: Request):
        qp = request.query_params
        return JSONResponse(
            _search(
                city=qp.get("city", ""),
                min_beds=int(qp.get("min_beds", "0")),
                max_price_cents=int(qp.get("max_price_cents", "0")),
                query=qp.get("q", ""),
                limit=int(qp.get("limit", "10")),
                neighborhood=qp.get("neighborhood", ""),
                listing_type=qp.get("listing_type", ""),
            )
        )

    @mcp.custom_route("/listings/compare", methods=["POST"])
    async def http_compare(request: Request):
        body = await request.json()
        ids = body.get("ids", []) if isinstance(body, dict) else []
        return JSONResponse(await compare_listings(ids))

    @mcp.custom_route("/listings/{listing_id}", methods=["GET"])
    async def http_detail(request: Request):
        listing_id = request.path_params["listing_id"]
        for listing in _LISTINGS:
            if listing["id"] == listing_id:
                return JSONResponse(listing)
        return JSONResponse({"error": f"listing {listing_id} not found"}, status_code=404)

    @mcp.custom_route("/tours/slots", methods=["GET"])
    async def http_slots(request: Request):
        qp = request.query_params
        return JSONResponse(await find_slots(qp.get("listing_id", ""), qp.get("from", ""), qp.get("to", "")))

    @mcp.custom_route("/tours/book", methods=["POST"])
    async def http_book(request: Request):
        body = await request.json()
        return JSONResponse(await book_tour(body.get("listing_id", ""), body.get("slot", ""), body.get("user_email", "")))
