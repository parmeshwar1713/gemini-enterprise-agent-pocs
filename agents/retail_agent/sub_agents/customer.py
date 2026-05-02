from google.adk.agents import Agent

from ..config import settings
from ..prompts import CUSTOMER
from ..tools.catalog_rag import rag_search_catalog
from ..tools.orders_api import get_orders

customer_agent = Agent(
    name="CustomerAgent",
    model=settings.worker_model,
    description="Product Q&A, comparison, recommendations, and order history.",
    instruction=CUSTOMER.format(brand="ACME Retail"),
    tools=[rag_search_catalog, get_orders],
)
