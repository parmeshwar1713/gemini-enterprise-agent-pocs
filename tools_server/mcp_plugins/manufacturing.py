from __future__ import annotations

import math
import random
import uuid
from typing import Any

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

_ASSETS = {
    "PUMP-7A": {"type": "centrifugal_pump", "location": "Building-1", "criticality": "high"},
    "PUMP-7B": {"type": "centrifugal_pump", "location": "Building-1", "criticality": "high"},
    "PUMP-3C": {"type": "centrifugal_pump", "location": "Building-2", "criticality": "medium"},
    "CONV-12": {"type": "conveyor", "location": "Warehouse", "criticality": "high"},
    "CONV-14": {"type": "conveyor", "location": "Warehouse", "criticality": "medium"},
    "CNC-12": {"type": "cnc_spindle", "location": "Machining-Bay-A", "criticality": "high"},
    "CNC-15": {"type": "cnc_spindle", "location": "Machining-Bay-B", "criticality": "high"},
    "CHILLER-01": {"type": "hvac_compressor", "location": "Utility-Room", "criticality": "high"},
    "CHILLER-02": {"type": "hvac_compressor", "location": "Utility-Room", "criticality": "medium"},
    "ROBOT-04": {"type": "robotic_arm", "location": "Assembly-Line-2", "criticality": "high"},
    "ROBOT-09": {"type": "robotic_arm", "location": "Assembly-Line-4", "criticality": "medium"},
    "BOILER-02": {"type": "industrial_boiler", "location": "Utility-Room", "criticality": "high"},
    "FAN-18": {"type": "exhaust_fan", "location": "Paint-Booth", "criticality": "medium"},
    "PRESS-02": {"type": "hydraulic_press", "location": "Forming-Line", "criticality": "high"},
}

_METRIC_BASELINES = {
    "vibration": {"centrifugal_pump": 1.5, "conveyor": 2.0, "cnc_spindle": 0.8, "hvac_compressor": 1.0, "robotic_arm": 0.6, "exhaust_fan": 1.8, "hydraulic_press": 1.1},
    "temperature": {"centrifugal_pump": 65.0, "conveyor": 55.0, "cnc_spindle": 70.0, "hvac_compressor": 82.0, "robotic_arm": 48.0, "industrial_boiler": 154.0, "hydraulic_press": 68.0},
    "current": {"centrifugal_pump": 12.0, "conveyor": 18.0, "cnc_spindle": 8.0, "hvac_compressor": 15.0, "robotic_arm": 11.0, "exhaust_fan": 9.0, "hydraulic_press": 28.0},
    "pressure": {"centrifugal_pump": 3.5, "hvac_compressor": 8.0, "industrial_boiler": 9.5, "hydraulic_press": 145.0},
    "speed_rpm": {"centrifugal_pump": 1480.0, "cnc_spindle": 8000.0, "exhaust_fan": 1725.0},
    "cycle_time": {"robotic_arm": 42.0, "hydraulic_press": 18.0},
}
_ANOMALY_ASSETS = {"PUMP-7A", "PUMP-7B", "CNC-12", "CONV-12", "CHILLER-01", "ROBOT-04", "BOILER-02", "PRESS-02"}
_PARTS = {
    "BRG-204A": {"description": "Drive-end deep-groove ball bearing", "in_stock_qty": 4, "lead_time_days": 0, "unit_cost_cents": 8500},
    "SEAL-19B": {"description": "Mechanical shaft seal, 19mm bore", "in_stock_qty": 2, "lead_time_days": 2, "unit_cost_cents": 22000},
    "COUP-77": {"description": "Flexible jaw coupling insert", "in_stock_qty": 6, "lead_time_days": 0, "unit_cost_cents": 4200},
    "SPINDLE-BRG-A": {"description": "CNC spindle angular-contact bearing pair", "in_stock_qty": 1, "lead_time_days": 10, "unit_cost_cents": 85000},
    "REFRIG-R410A-30LB": {"description": "R-410A refrigerant cylinder, 30 lb", "in_stock_qty": 2, "lead_time_days": 1, "unit_cost_cents": 18000},
    "COMP-VALVE-KIT-7": {"description": "Compressor valve rebuild kit, 7-ton", "in_stock_qty": 1, "lead_time_days": 7, "unit_cost_cents": 95000},
    "ROBOT-SRV-DRV-04": {"description": "Axis-4 servo drive module for robotic arm", "in_stock_qty": 1, "lead_time_days": 5, "unit_cost_cents": 142000},
    "ROBOT-HRNS-A2": {"description": "Robot wrist harness assembly, line A2", "in_stock_qty": 2, "lead_time_days": 3, "unit_cost_cents": 38000},
    "BOILER-IGN-CTRL": {"description": "Boiler ignition controller board", "in_stock_qty": 1, "lead_time_days": 7, "unit_cost_cents": 76000},
    "VALVE-PRV-150": {"description": "150 psi pressure relief valve", "in_stock_qty": 3, "lead_time_days": 0, "unit_cost_cents": 18500},
    "FAN-BELT-B48": {"description": "B48 V-belt for exhaust fan drive", "in_stock_qty": 6, "lead_time_days": 0, "unit_cost_cents": 2900},
    "HYD-SEAL-KIT-02": {"description": "Hydraulic press cylinder seal kit", "in_stock_qty": 2, "lead_time_days": 4, "unit_cost_cents": 54000},
    "FILTER-HYD-10U": {"description": "10 micron hydraulic return filter", "in_stock_qty": 10, "lead_time_days": 0, "unit_cost_cents": 4800},
}


def _telemetry(asset: str, metric: str, window_minutes: int = 60) -> dict[str, Any]:
    rng = random.Random(hash((asset, metric)) & 0xFFFFFFFF)
    asset_info = _ASSETS.get(asset, {"type": "unknown"})
    asset_type = asset_info.get("type", "unknown")
    base = _METRIC_BASELINES.get(metric, {}).get(asset_type, 1.0)
    n = max(1, window_minutes)
    samples = []
    drift = 0.0
    for i in range(n):
        if asset in _ANOMALY_ASSETS and i > n * 0.7:
            drift += 0.025
        value = base + rng.gauss(0, 0.08) + drift + (math.sin(i / 6) * 0.05)
        samples.append({"t_minus_min": n - i, "value": round(value, 4)})
    vals = [s["value"] for s in samples]
    return {
        "asset": asset,
        "asset_type": asset_type,
        "metric": metric,
        "window_minutes": n,
        "samples": samples,
        "stats": {
            "min": round(min(vals), 4),
            "max": round(max(vals), 4),
            "mean": round(sum(vals) / len(vals), 4),
            "trend": "rising" if drift > 0.3 else "stable",
        },
    }


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def query_telemetry(asset: str, metric: str, window_minutes: int = 60) -> dict[str, Any]:
        """Return deterministic synthetic telemetry for an asset and metric."""
        return _telemetry(asset, metric, window_minutes)

    @mcp.tool()
    async def lookup_parts(part_numbers: list[str]) -> dict[str, Any]:
        """Look up replacement parts and stock status."""
        out = []
        for part_number in part_numbers:
            if part_number in _PARTS:
                out.append({"part_number": part_number, **_PARTS[part_number]})
            else:
                out.append({"part_number": part_number, "description": f"Unknown part {part_number}", "in_stock_qty": 0, "lead_time_days": 14, "unit_cost_cents": 0})
        return {"parts": out}

    @mcp.tool()
    async def create_workorder_draft(asset: str, summary: str, parts: list[str], priority: str = "normal") -> dict[str, Any]:
        """Create a CMMS work-order draft. Human approval is still required."""
        return {
            "workorder_id": f"WO-{uuid.uuid4().hex[:8].upper()}",
            "status": "DRAFT",
            "asset": asset,
            "asset_info": _ASSETS.get(asset, {}),
            "summary": summary,
            "parts": parts,
            "priority": priority,
            "requires_approval_by": "plant_manager" if priority == "emergency" else "maintenance_supervisor",
            "estimated_labor_hours": 4 if priority in ("high", "emergency") else 8,
        }

    @mcp.custom_route("/telemetry", methods=["GET"])
    async def http_telemetry(request: Request):
        qp = request.query_params
        return JSONResponse(_telemetry(qp.get("asset", ""), qp.get("metric", ""), int(qp.get("window_minutes", "60"))))

    @mcp.custom_route("/assets", methods=["GET"])
    async def http_assets(request: Request):
        asset_type = request.query_params.get("asset_type", "")
        criticality = request.query_params.get("criticality", "")
        out = [
            {"asset_id": asset_id, **info}
            for asset_id, info in _ASSETS.items()
            if (not asset_type or info["type"] == asset_type) and (not criticality or info["criticality"] == criticality)
        ]
        return JSONResponse({"assets": out})

    @mcp.custom_route("/assets/{asset_id}", methods=["GET"])
    async def http_asset_detail(request: Request):
        asset_id = request.path_params["asset_id"]
        info = _ASSETS.get(asset_id)
        if not info:
            return JSONResponse({"error": f"asset {asset_id} not found"}, status_code=404)
        return JSONResponse({"asset_id": asset_id, **info})

    @mcp.custom_route("/parts/lookup", methods=["POST"])
    async def http_parts(request: Request):
        body = await request.json()
        return JSONResponse(await lookup_parts(body.get("part_numbers", []) if isinstance(body, dict) else []))

    @mcp.custom_route("/workorders/draft", methods=["POST"])
    async def http_workorder(request: Request):
        body = await request.json()
        return JSONResponse(
            await create_workorder_draft(
                body.get("asset", ""),
                body.get("summary", ""),
                body.get("parts", []),
                body.get("priority", "normal"),
            )
        )

    @mcp.custom_route("/workorders", methods=["GET"])
    async def http_workorders(request: Request):
        asset = request.query_params.get("asset", "")
        status = request.query_params.get("status", "DRAFT")
        sample = [
            {"workorder_id": "WO-A1B2C3D4", "status": "OPEN", "asset": "PUMP-3C", "summary": "Scheduled seal replacement", "priority": "normal"},
            {"workorder_id": "WO-E5F6G7H8", "status": "IN_PROGRESS", "asset": "CONV-14", "summary": "Return roller replacement building 2", "priority": "normal"},
            {"workorder_id": "WO-I9J0K1L2", "status": "DRAFT", "asset": "CHILLER-02", "summary": "Quarterly refrigerant charge check", "priority": "low"},
            {"workorder_id": "WO-M3N4O5P6", "status": "OPEN", "asset": "ROBOT-09", "summary": "Inspect wrist harness after intermittent axis fault", "priority": "high"},
            {"workorder_id": "WO-Q7R8S9T0", "status": "DRAFT", "asset": "BOILER-02", "summary": "Review pressure drift and verify relief valve calibration", "priority": "high"},
        ]
        return JSONResponse({"workorders": [w for w in sample if (not asset or w["asset"] == asset) and (not status or w["status"] == status)]})
