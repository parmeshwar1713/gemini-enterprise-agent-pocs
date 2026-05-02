import os

from google.adk.agents import Agent

from ..prompts import KNOWLEDGE
from ..tools.docs_rag import rag_search_docs

knowledge_agent = Agent(
    name="PropertyKnowledgeAgent",
    model=os.environ.get("WORKER_MODEL", "gemini-2.5-flash"),
    description="Grounded Q&A over legal, HOA, lease, contract docs.",
    instruction=KNOWLEDGE,
    tools=[rag_search_docs],
)
