import os

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

from .prompts import ORCHESTRATOR
from .sub_agents.buyer import buyer_agent
from .sub_agents.knowledge import knowledge_agent
from .sub_agents.scheduler import scheduler_agent

root_agent = Agent(
    name="PropTechOrchestrator",
    model=os.environ.get("ORCHESTRATOR_MODEL", "gemini-2.5-pro"),
    description="Routes property queries to specialist agents and composes the final answer.",
    instruction=ORCHESTRATOR.format(brand="ACME Realty"),
    tools=[
        AgentTool(agent=buyer_agent),
        AgentTool(agent=knowledge_agent),
        AgentTool(agent=scheduler_agent),
    ],
)
