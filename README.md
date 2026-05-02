# GEAP — Three Production-Grade POCs

Multi-agent POCs for **Retail**, **PropTech**, and **Manufacturing** on the
**Gemini Enterprise Agent Platform** (Vertex AI + ADK).

## Current Status

| Component | Status |
| --- | --- |
| Cloud Run MCP tool gateway | Deployed |
| Retail Agent | Deployed to Vertex AI Agent Engine |
| PropTech Agent | Deployed to Vertex AI Agent Engine |
| Manufacturing Agent | Deployed to Vertex AI Agent Engine |
| Project documentation | Complete |
| Architecture and flow diagrams | Complete |
| Offline evaluation | Available through `make eval-all` |

## Quick Demo Prompts

Use these prompts for a fast review of the three deployed Gemini Enterprise
agents:

```text
Retail: Find me a stable kayak for fishing and check if it is available in store 091.

PropTech: Find me 2-bedroom properties in Boston and compare the best options.

Manufacturing: ROBOT-04 has a wrist axis fault. Diagnose likely causes and suggest parts or work order steps.
```

## Architecture At A Glance

![POC_GEAP architecture diagram](architecture_diagram.png)

The POC routes Gemini Enterprise users to three domain orchestrators. Each
orchestrator delegates to specialist sub-agents, which call retrieval,
BigQuery, and the Cloud Run MCP tool gateway for grounded enterprise-style
answers.

For the detailed walkthrough, see
[docs/end-to-end-flow.md](docs/end-to-end-flow.md) and
[docs/POC_GEAP_Project_Documentation.html](docs/POC_GEAP_Project_Documentation.html).

## Demo Screenshots

| Retail | PropTech | Manufacturing |
| --- | --- | --- |
| ![Retail demo screenshot](docs/screenshots/retail_demo.png) | ![PropTech demo screenshot](docs/screenshots/proptech_demo.png) | ![Manufacturing demo screenshot](docs/screenshots/manufacturing_demo.png) |

## Layout

```
.
├── agents/
│   ├── retail_agent/          # CustomerAgent, InventoryAgent, PromotionAgent
│   ├── proptech_agent/        # BuyerAssistant, PropertyKnowledgeAgent, SchedulerAgent
│   └── manufacturing_agent/   # MonitoringAgent, DiagnosticsAgent, RecommendationAgent
├── tools_server/              # FastMCP gateway + REST shims for ALL three domains
├── knowledge/{retail,proptech,manufacturing}/   # Sample docs for retrieval
├── eval/
│   ├── golden/{retail,proptech,manufacturing}.jsonl
│   └── run_eval.py            # tool-call F1 + latency
├── scripts/
│   ├── create_knowledge.py    # Build GenAI embedding indexes
│   └── deploy.py              # Push to Agent Runtime
├── ingestion/                 # Catalog -> GenAI embeddings (retail-specific)
├── infra/terraform/           # KMS/CMEK, BQ, SAs, gateway policy
├── pyproject.toml  Makefile  requirements.txt  .env.example
```

## Quickstart

```bash
python -m venv .venv                # one-time
make install                        # installs deps + editable agents pkg
cp .env.example .env                # fill GOOGLE_CLOUD_PROJECT etc.
make tools-serve                    # terminal A — MCP tool gateway :8080
make run                            # terminal B — ADK web UI :8000
```

Open http://127.0.0.1:8000 → pick `retail_agent` / `proptech_agent` /
`manufacturing_agent` from the dropdown.

## Optional — Knowledge & Eval & Deploy

```bash
make knowledge                      # builds google-genai embeddings + local vector indexes
make knowledge-cloud                # uploads datapoints + creates Vertex AI Vector Search indexes
make knowledge-cloud-deploy         # attempts endpoint creation + online index deployment
make eval-all                       # offline tool-call F1 + latency for all 3
make deploy-all                     # push all 3 orchestrators to Vertex Agent Runtime
```

`make knowledge-cloud` creates the managed Vertex AI Vector Search indexes and
prints the `*_VECTOR_INDEX_RESOURCE_NAME` plus metadata GCS paths. Keep
`RETRIEVAL_BACKEND=local` for a reliable demo until an index is successfully
deployed to an endpoint.

`make knowledge-cloud-deploy` prints the `*_VECTOR_INDEX_ENDPOINT`,
`*_VECTOR_DEPLOYED_INDEX_ID`, and `*_VECTOR_METADATA_GCS_URI` values only after
online deployment succeeds. If public endpoint deployment is blocked by Google
Cloud IAM/customer-boundary policy, keep the created
`*_VECTOR_INDEX_RESOURCE_NAME` values and deploy the indexes to an org-approved
public endpoint or VPC/PSC endpoint before setting
`RETRIEVAL_BACKEND=vertex_vector_search`.

Current cloud status for this POC project:

- Vertex AI Vector Search indexes are created for retail, proptech, and manufacturing.
- A retail public endpoint exists, but index deployment to that endpoint is blocked by Google Cloud internal IAM policy: `CloudIAMInternal.SetPolicy FAILED_PRECONDITION`.
- The application remains demo-ready with local GenAI vector retrieval.
- The MCP tool gateway is designed to run on Cloud Run.
- All three ADK orchestrators are deployed to Vertex AI Agent Engine.

## Cloud Deployment Path

Deploy the MCP tool gateway first because cloud-hosted agents cannot call
`localhost`:

```bash
gcloud run deploy geap-tools-gateway \
  --project=YOUR_GCP_PROJECT_ID \
  --region=us-central1 \
  --source=. \
  --allow-unauthenticated \
  --set-env-vars=MCP_HOST=0.0.0.0,MCP_PORT=8080
```

Copy the Cloud Run service URL into `.env`:

```env
TOOLS_SERVER_URL=https://YOUR-CLOUD-RUN-URL
RETRIEVAL_BACKEND=local
```

Keep `LOCAL_VECTOR_INDEX_DIR=build/vector_index` for local runs. The Agent
Engine deploy script automatically maps the bundled remote index directory to
`vector_index`.

Then deploy the ADK orchestrators to Vertex AI Agent Engine:

```bash
make deploy-all
```

The deploy script bundles the agent packages, retrieval code, and local vector
indexes so the remote agents can run even while online Vector Search endpoint
deployment is blocked.

**Cleanup/cost note:** each Agent Engine deployment can create new reasoning
engine resources. After demos or redeployments, delete older unused reasoning
engines and Cloud Run revisions that are no longer needed to avoid clutter and
unnecessary cost.

After `make deploy-all` prints the `projects/.../locations/.../reasoningEngines/...`
resource names, register each ADK agent in Gemini Enterprise:

```text
Retail:
projects/YOUR_PROJECT_NUMBER/locations/us-central1/reasoningEngines/YOUR_RETAIL_REASONING_ENGINE_ID

PropTech:
projects/YOUR_PROJECT_NUMBER/locations/us-central1/reasoningEngines/YOUR_PROPTECH_REASONING_ENGINE_ID

Manufacturing:
projects/YOUR_PROJECT_NUMBER/locations/us-central1/reasoningEngines/YOUR_MANUFACTURING_REASONING_ENGINE_ID
```

1. Open **Gemini Enterprise** in Google Cloud Console.
2. Select or create your Gemini Enterprise app.
3. Go to **Agents** > **Add agents**.
4. Choose **Custom agent via Agent Engine**.
5. Paste the Agent Engine reasoning engine resource path printed by `make deploy-all`.
6. Add a clear display name and description for retail, proptech, or manufacturing.

## Example Questions

Use these prompts to quickly test the three Gemini Enterprise agents.

### GEAP Retail Agent

1. Find me a stable kayak for fishing and check if it is available in store 091.
2. I need a lightweight tent for backpacking. Recommend one and explain why.
3. Check promotions for KAYAK-10-BLU and calculate the final price for a gold loyalty customer.
4. Which stores near 94105 can help me buy outdoor gear today?
5. Is the AquaGlide Sentinel 10 Kayak a good fit for fishing, and what accessories should I consider?

### GEAP PropTech Agent

1. Find me 2-bedroom properties in Boston and compare the best options.
2. Compare listings L-1001, L-1004, and L-1006 for price, HOA, parking, and location.
3. What should I inspect before buying an older condo in Massachusetts?
4. Show available tour slots for listing L-1001 next week.
5. I want a Boston condo with parking and at least 2 bedrooms. What should I shortlist?

### GEAP Manufacturing Agent

1. ROBOT-04 has a wrist axis fault. Diagnose likely causes and suggest parts or work order steps.
2. Check telemetry for FAN-18 and tell me whether there are signs of belt or vibration issues.
3. BOILER-02 is showing ignition instability. What SOP checks should maintenance perform?
4. Find replacement parts for ROBOT-SRV-DRV-04 and explain when they would be used.
5. Draft a maintenance work order for PRESS-02 with a suspected hydraulic seal issue.

Per-domain shortcuts: `make eval-retail`, `make eval-proptech`, `make eval-manufacturing`.

Override venv path: `make install VENV=path/to/venv`. Update deps later with `make update`.

## End-to-End Flow

Full project documentation is available in
[docs/POC_GEAP_Project_Documentation.html](docs/POC_GEAP_Project_Documentation.html).
The main architecture diagram is available as
[architecture_diagram.png](architecture_diagram.png) and
[architecture_diagram.svg](architecture_diagram.svg).

See the visual walkthrough in [docs/end-to-end-flow.md](docs/end-to-end-flow.md).
If Mermaid diagrams do not render in your IDE, open [docs/end-to-end-flow.html](docs/end-to-end-flow.html).
For a shareable image, use [docs/end-to-end-flow.png](docs/end-to-end-flow.png).
For slide decks or large screens, use [docs/end-to-end-flow-high-res.png](docs/end-to-end-flow-high-res.png).

## Sharing Access

Gemini Enterprise agents are not public "anyone with the link" experiences.
Testers need access to the Gemini Enterprise app and the specific custom agent.
Share agents from **Gemini Enterprise** > **Agents** > selected agent >
**User permissions**, then add an allowed user or Google Group.

## Phases

1. Foundation (Terraform) → 2. Single-agent (CustomerAgent + retrieval) → 3. Multi-agent + Memory → 4. Gateway policies + Eval → 5. Agent Runtime deploy.

See code comments for implementation notes; per-agent system prompts live in
[agents/retail_agent/prompts.py](agents/retail_agent/prompts.py),
[agents/proptech_agent/prompts.py](agents/proptech_agent/prompts.py), and
[agents/manufacturing_agent/prompts.py](agents/manufacturing_agent/prompts.py).
