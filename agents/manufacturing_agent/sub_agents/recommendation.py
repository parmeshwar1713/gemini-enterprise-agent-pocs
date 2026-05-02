import os

from google.adk.agents import Agent

from ..prompts import RECOMMENDATION
from ..tools.cmms import create_workorder_draft, lookup_parts

recommendation_agent = Agent(
    name="RecommendationAgent",
    model=os.environ.get("WORKER_MODEL", "gemini-2.5-flash"),
    description="Maintenance plans and CMMS work-order drafts (human-approved).",
    instruction=RECOMMENDATION,
    tools=[lookup_parts, create_workorder_draft],
)
