# POC_GEAP End-to-End Flow

If your Markdown viewer does not render Mermaid diagrams, open the standalone visual version:
[docs/end-to-end-flow.html](end-to-end-flow.html).

For presentations or chat sharing, use the PNG export:
[docs/end-to-end-flow.png](end-to-end-flow.png).

For large screens or slide decks, use the high-resolution PNG export:
[docs/end-to-end-flow-high-res.png](end-to-end-flow-high-res.png).

This project demonstrates three Gemini Enterprise Agent Platform POCs on one shared architecture:

- **Retail**: shopper assistance, product discovery, inventory, order history, and promotions.
- **PropTech**: listing discovery, property document Q&A, comparison, and tour booking.
- **Manufacturing**: plant telemetry monitoring, diagnostics, SOP grounding, parts lookup, and CMMS draft work orders.

## Executive Flow

```mermaid
flowchart LR
    U[User or evaluator] --> UI[ADK Web UI<br/>make run :8000]
    UI --> PICK{Select domain agent}

    PICK --> RO[RetailOrchestrator]
    PICK --> PO[PropTechOrchestrator]
    PICK --> MO[ManufacturingOrchestrator]

    subgraph RETAIL[Retail Multi-Agent POC]
        RO --> RC[CustomerAgent<br/>product Q&A, recommendations, orders]
        RO --> RI[InventoryAgent<br/>stock, stores, restock ETA]
        RO --> RP[PromotionAgent<br/>discounts, loyalty pricing]
    end

    subgraph PROPTECH[PropTech Multi-Agent POC]
        PO --> PB[BuyerAssistant<br/>search and compare listings]
        PO --> PK[PropertyKnowledgeAgent<br/>legal, HOA, lease Q&A]
        PO --> PS[SchedulerAgent<br/>tour slots and booking]
    end

    subgraph MFG[Manufacturing Multi-Agent POC]
        MO --> MM[MonitoringAgent<br/>telemetry summaries, anomalies]
        MO --> MD[DiagnosticsAgent<br/>root-cause hypotheses]
        MO --> MR[RecommendationAgent<br/>maintenance plan, draft work order]
    end

    RC --> RET[(google-genai Embeddings<br/>+ Vector Search Retrieval)]
    PK --> RET
    MD --> RET

    RC --> BQ[(BigQuery<br/>order history)]

    RI --> TS[MCP Tool Gateway<br/>make tools-serve :8080]
    RP --> TS
    PB --> TS
    PS --> TS
    MM --> TS
    MD --> TS
    MR --> TS

    TS --> MOCK[Mock enterprise systems<br/>inventory, listings, telemetry,<br/>parts, calendar, CMMS]
    RET --> KB[Domain knowledge files<br/>sample docs and catalog]

    RO --> ANS[Grounded final answer]
    PO --> ANS
    MO --> ANS
    ANS --> U

    classDef entry fill:#0f766e,color:#fff,stroke:#115e59,stroke-width:2px;
    classDef orch fill:#1d4ed8,color:#fff,stroke:#1e3a8a,stroke-width:2px;
    classDef agent fill:#ecfeff,color:#164e63,stroke:#0891b2;
    classDef data fill:#fef3c7,color:#78350f,stroke:#f59e0b;
    classDef answer fill:#16a34a,color:#fff,stroke:#166534,stroke-width:2px;

    class U,UI,PICK entry;
    class RO,PO,MO orch;
    class RC,RI,RP,PB,PK,PS,MM,MD,MR agent;
    class RET,BQ,TS,MOCK,KB data;
    class ANS answer;
```

## Runtime Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as ADK Web UI
    participant O as Domain Orchestrator
    participant A as Specialist Agent
    participant T as Tool or Data Source
    participant F as Final Response

    User->>UI: Ask a retail, proptech, or manufacturing question
    UI->>O: Send message to selected root_agent
    O->>O: Interpret intent and choose specialist
    O->>A: Delegate task through AgentTool
    A->>T: Call retrieval, BigQuery, or MCP/REST-shim tool
    T-->>A: Return grounded data
    A-->>O: Return specialist finding
    O->>F: Compose answer with citations, numbers, or next action
    F-->>User: Explain result and recommended action
```

## Domain Drill-Downs

### Retail

```mermaid
flowchart TD
    Q[Shopper question] --> O[RetailOrchestrator]
    O --> C[CustomerAgent]
    O --> I[InventoryAgent]
    O --> P[PromotionAgent]

    C --> CAT[rag_search_catalog<br/>GenAI + Vector Search product index]
    C --> ORD[get_orders<br/>BigQuery row-filtered orders]

    I --> STOCK[get_stock<br/>/inventory]
    I --> STORE[nearest_stores<br/>/stores/nearest]
    I --> ETA[restock_eta<br/>/inventory/restock]

    P --> PROMO[get_promotions<br/>/promotions]
    P --> PRICE[compute_final_price<br/>deterministic pricing logic]

    CAT --> OUT[Product answer]
    ORD --> OUT
    STOCK --> OUT
    STORE --> OUT
    ETA --> OUT
    PROMO --> OUT
    PRICE --> OUT
```

### PropTech

```mermaid
flowchart TD
    Q[Buyer or tenant question] --> O[PropTechOrchestrator]
    O --> B[BuyerAssistant]
    O --> K[PropertyKnowledgeAgent]
    O --> S[SchedulerAgent]

    B --> SEARCH[search_listings<br/>/listings/search]
    B --> COMPARE[compare_listings<br/>/listings/compare]

    K --> DOCS[rag_search_docs<br/>GenAI + Vector Search property docs]

    S --> SLOTS[find_slots<br/>/tours/slots]
    S --> BOOK[book_tour<br/>/tours/book]

    SEARCH --> OUT[Shortlist, compare, explain, or book]
    COMPARE --> OUT
    DOCS --> OUT
    SLOTS --> OUT
    BOOK --> OUT
```

### Manufacturing

```mermaid
flowchart TD
    Q[Plant operations question] --> O[ManufacturingOrchestrator]
    O --> M[MonitoringAgent]
    O --> D[DiagnosticsAgent]
    O --> R[RecommendationAgent]

    M --> TEL1[query_telemetry<br/>/telemetry]
    D --> TEL2[query_telemetry<br/>/telemetry]
    D --> SOP[rag_search_sop<br/>GenAI + Vector Search SOP index]

    R --> PARTS[lookup_parts<br/>/parts/lookup]
    R --> WO[create_workorder_draft<br/>/workorders/draft]

    TEL1 --> SUMMARY[Anomaly summary]
    TEL2 --> DIAG[Root cause and SOP-grounded recommendation]
    SOP --> DIAG
    PARTS --> PLAN[Maintenance plan]
    WO --> APPROVAL[Draft work order<br/>human approval required]
```

## Build, Evaluate, Deploy

```mermaid
flowchart LR
    DEV[Developer] --> INSTALL[make install]
    INSTALL --> SERVE[make tools-serve<br/>MCP tool gateway]
    SERVE --> RUN[make run<br/>ADK web UI]

    DEV --> KNOW[make knowledge]
    KNOW --> GCS[Upload knowledge files<br/>to GCS staging bucket]
    GCS --> CORPUS[Build embeddings<br/>and Vector Search JSONL]
    CORPUS --> ENV[Use local index or<br/>configure Vector Search endpoint]

    DEV --> EVAL[make eval-all]
    EVAL --> GOLDEN[eval/golden/*.jsonl]
    GOLDEN --> METRICS[Tool-call F1<br/>p50/p95 latency<br/>eval/last_run_*.json]

    DEV --> DEPLOY[make deploy-all]
    DEPLOY --> RUNTIME[Vertex Agent Runtime<br/>geap-*-orchestrator]
```

## How To Read The POC In One Minute

1. **Start locally** with `make tools-serve` for the MCP tool gateway and `make run` for the ADK web UI.
2. **Pick one root agent**: `retail_agent`, `proptech_agent`, or `manufacturing_agent`.
3. **The orchestrator routes the request** to the right specialist sub-agent.
4. **Specialists call tools** for live data, document retrieval, pricing logic, scheduling, telemetry, or CMMS actions.
5. **The orchestrator composes the final response** using the specialist result and grounded source data.
6. **Optional production steps** upload Vector Search data, run golden-set evaluation, and deploy the orchestrators to Vertex Agent Runtime.
