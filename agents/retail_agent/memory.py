"""Memory Bank wrapper using Vertex Agent Engine sessions/memory.

In ADK, prefer the built-in VertexAiMemoryBankService for cross-session
recall (user prefs, shopping context). This module exposes a thin helper for
local dev so the agent code is identical in both environments.
"""

from google.adk.memory import InMemoryMemoryService, VertexAiMemoryBankService

from .config import settings


def build_memory_service():
    if settings.agent_engine_id:
        return VertexAiMemoryBankService(
            agent_engine_id=settings.agent_engine_id,
            project=settings.google_cloud_project,
            location=settings.google_cloud_location,
        )
    return InMemoryMemoryService()
