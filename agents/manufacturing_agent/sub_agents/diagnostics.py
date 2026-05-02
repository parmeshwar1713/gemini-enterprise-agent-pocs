import os

from google.adk.agents import Agent

from ..prompts import DIAGNOSTICS
from ..tools.sop_rag import rag_search_sop
from ..tools.telemetry import query_telemetry

diagnostics_agent = Agent(
    name="DiagnosticsAgent",
    model=os.environ.get("WORKER_MODEL", "gemini-2.5-flash"),
    description="Root-cause hypotheses grounded in telemetry + SOPs.",
    instruction=DIAGNOSTICS,
    tools=[query_telemetry, rag_search_sop],
)
