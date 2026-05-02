import os

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

from .prompts import ORCHESTRATOR
from .sub_agents.diagnostics import diagnostics_agent
from .sub_agents.monitoring import monitoring_agent
from .sub_agents.recommendation import recommendation_agent

root_agent = Agent(
    name="ManufacturingOrchestrator",
    model=os.environ.get("ORCHESTRATOR_MODEL", "gemini-2.5-pro"),
    description="Plant operations: telemetry, diagnostics, maintenance.",
    instruction=ORCHESTRATOR.format(plant="ACME Plant 1"),
    tools=[
        AgentTool(agent=monitoring_agent),
        AgentTool(agent=diagnostics_agent),
        AgentTool(agent=recommendation_agent),
    ],
)
