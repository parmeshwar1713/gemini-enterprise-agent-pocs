"""Plugin loader for the GEAP MCP tool gateway."""

from __future__ import annotations

import logging
from importlib import import_module
from types import ModuleType
from typing import Sequence

from fastmcp import FastMCP

logger = logging.getLogger("geap.tools_gateway.plugins")


def load_plugins(spec: str | None, *, default_prefix: str = "tools_server.mcp_plugins.") -> list[ModuleType]:
    if not spec:
        return []

    plugins: list[ModuleType] = []
    for raw in spec.split(","):
        name = raw.strip().lower()
        if not name:
            continue
        if "." not in name:
            name = f"{default_prefix}{name}"
        plugin = import_module(name)
        logger.info("plugin_loaded plugin=%s", plugin.__name__)
        plugins.append(plugin)
    return plugins


def register_plugins(server: FastMCP, plugins: Sequence[ModuleType]) -> None:
    for plugin in plugins:
        register = getattr(plugin, "register", None)
        if not callable(register):
            raise RuntimeError(f"Plugin {plugin.__name__} must define register(server).")
        register(server)
        logger.info("plugin_registered plugin=%s", plugin.__name__)
