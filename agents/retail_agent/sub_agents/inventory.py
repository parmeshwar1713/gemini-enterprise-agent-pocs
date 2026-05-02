from google.adk.agents import Agent

from ..config import settings
from ..prompts import INVENTORY
from ..tools.inventory_api import get_stock, nearest_stores, restock_eta

inventory_agent = Agent(
    name="InventoryAgent",
    model=settings.worker_model,
    description="Real-time stock, store locator, restock ETA.",
    instruction=INVENTORY,
    tools=[get_stock, nearest_stores, restock_eta],
)
