import os

from google.adk.agents import Agent

from ..prompts import SCHEDULER
from ..tools.scheduler import book_tour, find_slots

scheduler_agent = Agent(
    name="SchedulerAgent",
    model=os.environ.get("WORKER_MODEL", "gemini-2.5-flash"),
    description="Find tour slots, book tours.",
    instruction=SCHEDULER,
    tools=[find_slots, book_tour],
)
