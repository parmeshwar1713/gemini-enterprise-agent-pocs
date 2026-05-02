"""Deploy the orchestrator + sub-agents to Vertex Agent Runtime (Agent Engine)."""

import vertexai
from vertexai import agent_engines

from .agent import root_agent
from .config import settings


def main() -> None:
    vertexai.init(
        project=settings.google_cloud_project,
        location=settings.google_cloud_location,
        staging_bucket=f"gs://{settings.google_cloud_project}-adk-staging",
    )

    remote = agent_engines.create(
        agent_engine=root_agent,
        requirements=[
            "google-adk>=1.18,<2",
            "google-genai>=1.72.0",
            "google-cloud-aiplatform[agent-engines]>=1.125.0",
            "google-cloud-bigquery>=3.25.0",
            "httpx>=0.27.0",
            "tenacity>=9.0.0",
            "pydantic-settings>=2.5.0",
        ],
        display_name="retail-orchestrator",
        description="Retail Shopping & Inventory Intelligence Orchestrator",
    )
    print(f"Deployed: {remote.resource_name}")


if __name__ == "__main__":
    main()
