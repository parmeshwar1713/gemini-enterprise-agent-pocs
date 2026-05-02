import os

from google.adk.agents import Agent

from ..prompts import MONITORING
from ..tools.telemetry import detect_anomaly, query_telemetry

monitoring_agent = Agent(
    name="MonitoringAgent",
    model=os.environ.get("WORKER_MODEL", "gemini-2.5-flash"),
    description="Telemetry summaries and anomaly detection.",
    instruction=MONITORING,
    tools=[query_telemetry, detect_anomaly],
)
