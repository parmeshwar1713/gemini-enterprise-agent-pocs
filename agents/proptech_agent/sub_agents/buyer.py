import os

from google.adk.agents import Agent

from ..prompts import BUYER
from ..tools.listings import compare_listings, search_listings

buyer_agent = Agent(
    name="BuyerAssistant",
    model=os.environ.get("WORKER_MODEL", "gemini-2.5-flash"),
    description="Property discovery, shortlisting, comparison.",
    instruction=BUYER,
    tools=[search_listings, compare_listings],
)
