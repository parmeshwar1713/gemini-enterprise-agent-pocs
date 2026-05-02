"""MCP tool gateway for the three GEAP POCs.

This follows the same pattern as the Sales Advisor server:
- FastMCP is the primary tool surface.
- Domain tools are registered through small plugins.
- REST compatibility shims are kept for ADK tool functions and non-MCP clients.

The mock data behind these tools stands in for enterprise systems during demos.
In production, the plugin implementations are where ERP/POS/MLS/CMMS/telemetry
connectors, policy checks, and audit logging would live.
"""

from __future__ import annotations

import logging
import os
import time
from contextlib import asynccontextmanager
from types import ModuleType

import uvicorn
from fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from .mcp_plugins import load_plugins, register_plugins

SERVER_NAME = os.getenv("SERVER_NAME", "GEAPToolGateway")
SERVER_VERSION = os.getenv("SERVER_VERSION", "1.0")
MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT", "8080"))
MCP_TRANSPORT = os.getenv("MCP_TRANSPORT", "http")
MCP_PLUGINS = os.getenv("MCP_PLUGINS", "retail,proptech,manufacturing")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
SERVER_START_TIME = time.time()

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("geap.tools_gateway")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        started = time.perf_counter()
        client = request.client.host if request.client else "-"
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            logger.exception(
                "request_failed method=%s path=%s client=%s duration_ms=%s",
                request.method,
                request.url.path,
                client,
                duration_ms,
            )
            raise

        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "request_completed method=%s path=%s status_code=%s client=%s duration_ms=%s",
            request.method,
            request.url.path,
            response.status_code,
            client,
            duration_ms,
        )
        return response


@asynccontextmanager
async def lifespan(server: FastMCP):
    logger.info(
        "gateway_starting name=%s version=%s transport=%s host=%s port=%s plugins=%s",
        SERVER_NAME,
        SERVER_VERSION,
        MCP_TRANSPORT,
        MCP_HOST,
        MCP_PORT,
        ",".join(p.__name__.rsplit(".", 1)[-1] for p in _LOADED_PLUGINS),
    )
    for plugin in _LOADED_PLUGINS:
        startup = getattr(plugin, "startup", None)
        if callable(startup):
            logger.info("plugin_startup plugin=%s", plugin.__name__)
            await startup(server)
    try:
        yield {}
    finally:
        for plugin in reversed(_LOADED_PLUGINS):
            shutdown = getattr(plugin, "shutdown", None)
            if callable(shutdown):
                logger.info("plugin_shutdown plugin=%s", plugin.__name__)
                await shutdown(server)
        logger.info("gateway_stopped name=%s", SERVER_NAME)


_LOADED_PLUGINS: list[ModuleType] = load_plugins(MCP_PLUGINS)
logger.info(
    "plugins_loaded plugins=%s",
    ",".join(p.__name__.rsplit(".", 1)[-1] for p in _LOADED_PLUGINS),
)

mcp = FastMCP(name=SERVER_NAME, lifespan=lifespan)
register_plugins(mcp, _LOADED_PLUGINS)


@mcp.custom_route("/health", methods=["GET"])
async def health(_: Request):
    logger.debug("health_check")
    return JSONResponse(
        {
            "status": "ok",
            "name": SERVER_NAME,
            "version": SERVER_VERSION,
            "uptime_seconds": round(time.time() - SERVER_START_TIME, 2),
            "plugins": [p.__name__.rsplit(".", 1)[-1] for p in _LOADED_PLUGINS],
        }
    )


@mcp.custom_route("/mcp/health", methods=["GET"])
async def mcp_health(request: Request):
    return await health(request)


@mcp.tool(name="health")
async def health_tool() -> dict[str, object]:
    """Return a lightweight MCP health payload."""
    logger.debug("health_tool_called")
    return {
        "status": "ok",
        "server": SERVER_NAME,
        "version": SERVER_VERSION,
        "transport": MCP_TRANSPORT,
        "port": MCP_PORT,
        "plugins": [p.__name__.rsplit(".", 1)[-1] for p in _LOADED_PLUGINS],
    }


app = mcp.http_app(transport=MCP_TRANSPORT)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == "__main__":
    uvicorn.run(app, host=MCP_HOST, port=MCP_PORT)
