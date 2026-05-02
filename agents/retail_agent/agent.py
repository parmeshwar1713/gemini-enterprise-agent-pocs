from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

from .config import settings
from .prompts import ORCHESTRATOR
from .sub_agents.customer import customer_agent
from .sub_agents.inventory import inventory_agent
from .sub_agents.promotion import promotion_agent

root_agent = Agent(
    name="RetailOrchestrator",
    model=settings.orchestrator_model,
    description="Routes shopper queries to specialist agents and composes the final answer.",
    instruction=ORCHESTRATOR.format(brand="ACME Retail"),
    tools=[
        AgentTool(agent=customer_agent),
        AgentTool(agent=inventory_agent),
        AgentTool(agent=promotion_agent),
    ],
)
