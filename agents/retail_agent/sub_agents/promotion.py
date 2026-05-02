from google.adk.agents import Agent

from ..config import settings
from ..prompts import PROMOTION
from ..tools.promotions import compute_final_price, get_promotions

promotion_agent = Agent(
    name="PromotionAgent",
    model=settings.worker_model,
    description="Final price computation with discounts and loyalty tier.",
    instruction=PROMOTION,
    tools=[get_promotions, compute_final_price],
)
