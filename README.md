# Data + AI + FDE Learning Academy — 35-Day Career Transformation

A Python 3.12 + FastAPI + SQLite + Bootstrap 5 learning platform built specifically for an experienced IT professional (**13.5 years** in `.NET`, `Microsoft Azure`, `Cloud Architecture`, `Application Modernization`, and `Technical Leadership`) transitioning into:

- **Forward Deployed Engineer (FDE)**
- **AI Solution Architect**
- **Azure Data Architect**
- **Data Engineering Advisor**
- **Enterprise AI Technical Consultant**
- **Data and AI Technical Advisor**

The academy focuses exclusively on **Data Engineering**, **Artificial Intelligence**, and **Forward Deployed Engineering**, mapping every concept directly from a senior `.NET` / Azure background to modern Data, AI, and customer-facing delivery workflows.

---

## Table of Contents

1. [Technology Stack](#1-technology-stack)
2. [Quick Start (No Batch Files Required)](#2-quick-start-no-batch-files-required)
3. [Project Architecture & File Layout](#3-project-architecture--file-layout)
4. [Curriculum Overview (3 Tracks, 15 Modules)](#4-curriculum-overview-3-tracks-15-modules)
5. [YouTube Video Learning Academy](#5-youtube-video-learning-academy)
6. [Official Learning Resource Discovery Engine](#6-official-learning-resource-discovery-engine)
7. [Microsoft & Databricks Certification Hub](#7-microsoft--databricks-certification-hub)
8. [Personalized 35-Day Roadmap (3 Hours/Day)](#8-personalized-35-day-roadmap-3-hoursday)
9. [REST API Reference](#9-rest-api-reference)
10. [Configuration & Environment Variables](#10-configuration--environment-variables)
11. [Running Tests](#11-running-tests)

---

## 1. Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Runtime** | Python 3.12 | Core application language |
| **Web Framework** | FastAPI + Uvicorn | Async web routes and JSON REST APIs |
| **Templating & UI** | Jinja2 + Bootstrap 5 + HTML5/CSS3/JS | Server-rendered views with dark/light theme toggle |
| **Database & ORM** | SQLite + SQLAlchemy 2.x | Auto-initialized persistent storage (`academy.db`) |
| **Visualizations** | Chart.js + Mermaid.js | Readiness/velocity charts & live architecture diagrams |
| **Video Academy** | YouTube IFrame Player API + YouTube Data API v3 | Embedded playback, progress tracking, live discovery |
| **HTTP Client** | HTTPX | Async YouTube Data API v3 calls & `robots.txt`-compliant URL verification |
| **Testing** | Pytest + FastAPI TestClient | Automated DB, route, API, and service verification |

---

## 2. Quick Start (No Batch Files Required)

1. Install dependencies (if not already installed in your Python 3.12 environment):

```bash
pip install -r requirements.txt
```

2. Start the application directly with Python:

```bash
python main.py
```

3. Open your browser at:

```text
http://127.0.0.1:8000
```

### What Happens on First Execution?
`main.py` calls `bootstrap_database()` (and FastAPI's `lifespan` hook) to automatically:
- Create `academy.db` (SQLite) and all tables via `init_db()`
- Idempotently populate all **3 Learning Tracks**, **15 Modules**, **Mermaid Architecture Diagrams**, **Interactive Quizzes**, **Verified YouTube Videos & Complete Playlists**, **Approved Official Source Registry**, **Verified Official Resources**, **Microsoft & Databricks Certifications**, **35-Day Roadmap**, and **Default Settings** via `seed_all()`

No `.bat` or `.cmd` files are needed.

---

## 3. Project Architecture & File Layout (Single-File Web Application)

The entire application — SQLAlchemy models, idempotent curriculum & video seeds, YouTube Data API v3 client, `robots.txt`-compliant HTTPX verifier, Proxy ML Studio JSON knowledge + RAG engine, FastAPI HTML & REST routes, Jinja2 white-theme templates, CSS, and interactive JS — is consolidated into a **single self-contained Python file (`main.py`)**.

```text
.
├── main.py                         # Complete standalone single-file Python web application
├── requirements.txt                # Python dependencies
├── pytest.ini                      # Pytest config
├── README.md                       # Complete documentation
├── academy.db                      # Auto-created SQLite database on first run
└── tests/
    ├── conftest.py                 # Isolated temporary SQLite fixtures
    ├── test_seed_and_db.py         # Curriculum, FDE case study, 35-day & certification validation
    ├── test_pages.py               # HTML route, white-theme, top-menu & JS syntax checks
    ├── test_api.py                 # REST endpoint & Proxy ML Studio RAG chat persistence tests
    └── test_services.py            # Mocked HTTPX tests for YouTube API v3 & robots.txt verifier
```

---

## 4. Curriculum Overview (3 Tracks, 15 Modules)

Every module includes a **13.5-Year .NET & Azure Architect Bridge**, technical deep-dive sections, code snippets, a **Mermaid.js reference diagram**, an **Enterprise Architecture Selection Matrix** (where applicable), an **Interactive Knowledge Check Quiz**, **Study Notes**, and embedded **YouTube Videos & Playlists**.

### Track 1 — Data Engineering (`/tracks/data-engineering`)
1. `de-fundamentals`: **Data Engineering Fundamentals & Enterprise Modeling** — OLTP vs OLAP, ETL vs ELT, batch vs streaming, warehouse/lake/lakehouse/data marts, Star & Snowflake schemas, SCD Types 1/2/3, CDC, advanced SQL, Python (Pandas, NumPy).
2. `azure-data-factory`: **Azure Data Factory & Enterprise Ingestion Orchestration** — ADF architecture, pipelines, activities, datasets, linked services, Azure/SHIR/SSIS IRs, Copy activity, Mapping Data Flows, triggers, incremental watermark loading, metadata-driven dynamic pipelines, CI/CD, on-prem migration.
3. `adls-gen2-medallion`: **Azure Data Lake Storage Gen2 & Medallion Architecture** — HNS, ABFSS, containers/directories, RBAC & POSIX ACLs, Managed Identities, partitioning, Parquet/Avro/CSV/JSON/Delta, lifecycle tiers, Bronze/Silver/Gold layers.
4. `databricks-spark`: **Azure Databricks, Apache Spark & Delta Lake** — Control vs Data Plane, Driver/Executors/DAG/Catalyst, PySpark & Spark SQL, narrow vs wide transforms, Delta Lake `_delta_log`/ACID/time travel, Unity Catalog, Workflows, Structured Streaming, AQE/skew/Liquid Clustering tuning, Databricks SQL.
5. `microsoft-fabric`: **Microsoft Fabric, OneLake & Real-Time Intelligence** — Unified SaaS F-SKUs, OneLake, Shortcuts (ADLS/S3/Dataverse), Fabric Data Factory, Lakehouse vs Warehouse, Notebooks, Eventstreams & KQL Eventhouse, Power BI Direct Lake, governance, Fabric vs ADF vs Databricks.
6. `modern-data-ecosystem`: **Modern Data Ecosystem, Governance & Architecture Selection** — Azure Synapse Analytics positioning, Azure SQL Database, Snowflake, Apache Kafka, Apache Airflow, Apache Iceberg, dbt, Azure Event Hubs, Microsoft Purview, data quality, lineage, DataOps, cost optimization.

### Track 2 — Artificial Intelligence (`/tracks/artificial-intelligence`)
1. `ai-ml-fundamentals`: **AI, Machine Learning, LLMs & Prompt Engineering** — AI/ML/DL/NLP, supervised vs unsupervised, Transformers, tokens, context windows, embeddings, inference metrics (TTFT/TPS), evaluation, prompt engineering.
2. `microsoft-foundry-azure-ai`: **Microsoft Foundry & Azure AI Platform** — Current **Microsoft Foundry** terminology mapped to legacy *Azure AI Studio* / *Azure AI Foundry*, Foundry Models (Model Catalog, Standard vs PTU), Azure OpenAI, Foundry Tools (Document Intelligence, Speech, Language), Azure AI Search, Content Safety, observability.
3. `enterprise-rag`: **Enterprise Retrieval-Augmented Generation (RAG)** — Layout-aware ingestion, chunking, embeddings, vector DBs, hybrid search (BM25 + Vector + RRF), semantic reranking, grounding, citations, GraphRAG, permission-aware RAG (Entra ACL trimming), RAGAS evaluation, hallucination mitigation.
4. `agentic-ai-mcp`: **Agentic AI, Multi-Agent Systems & Model Context Protocol (MCP)** — ReAct/Plan-Execute loops, tool/function calling, structured outputs, memory, multi-agent orchestration, HITL workflows, MCP (servers, tools, resources, prompts), A2A, Foundry Agent Service, Semantic Kernel, LangChain, LangGraph, OpenAI Agents SDK.
5. `ai-architecture-llmops`: **Enterprise AI Solution Architecture & Production LLMOps** — Cascading model routing, Azure APIM AI Gateways, Responsible AI, direct/indirect prompt injection defense (Prompt Shields, Spotlighting), Zero Data Retention, Private Link, FinOps optimization, OpenTelemetry, CI/CD evaluation pipelines.

### Track 3 — Forward Deployed Engineering (`/tracks/forward-deployed-engineering`)
Every FDE module contains a realistic **Customer Problem &rarr; Discovery Findings &rarr; Working Technical Solution &rarr; Measured Outcome** case study:
1. `fde-fundamentals`: **Forward Deployed Engineering Fundamentals & Discovery** — FDE vs Solution Architect vs SWE vs Consultant, 48-hour discovery spikes, stakeholder management. *Case Study: Manufacturing ERP Blind Spot*.
2. `solution-architecture-consulting`: **Solution Architecture, ADRs & Enterprise Technical Advisory** — NFRs, ADRs, trade-offs, TCO/ROI, build vs buy, proposals, workshops, mentoring. *Case Study: Healthcare Build-vs-Buy AI Assistant*.
3. `fde-engineering-implementation`: **FDE Engineering Implementation** — Python for `.NET` architects, FastAPI async APIs, Entra ID JWT/Managed Identity, rapid PoC-to-MVP, Git/GitHub, Docker, Terraform, Azure DevOps CI/CD, OpenTelemetry. *Case Study: FinTech Real-Time Credit Scoring Bridge*.
4. `customer-delivery-advisory`: **Customer Delivery, Production Readiness & Technical Advisory** — Onboarding, demos, pilots, customer landing zones, risk registers, PRR, governance, handover runbooks, adoption KPIs. *Case Study: Stalled Retail AI Pilot to 3,500-Store Production*.

---

## 5. YouTube Video Learning Academy

Accessible via `/academy` and embedded directly on every `/modules/{module_slug}` page:
- **Per-Topic Video Stage**: Primary Recommended Video, Recommended Complete Playlist, Additional Topic Videos, and Topic-Specific Search Links.
- **YouTube IFrame Player API** (`app/static/js/youtube_player.js`): Embedded playback with automatic watch-progress polling (every 5s), completion toggle (`>= 90%` auto-completes), bookmarking, and automatic **"Open on YouTube"** fallback when embedding is restricted.
- **Channel Classification**: Clearly badges **Official Channel** (Microsoft, Microsoft Developer, etc.) vs **Independent Educator** (John Savill's Technical Training, freeCodeCamp.org, DataTalksClub, Guy in a Cube, Krish Naik).
- **YouTube Data API v3 Live Discovery**: Search videos or playlists directly from `/academy` (using `YOUTUBE_API_KEY` or the key saved in `/settings`), inspect duration & embeddability, and pin discovered items into the local library. Falls back cleanly to curated records and topic search links when no API key is configured.

---

## 6. Official Learning Resource Discovery Engine

Accessible at `/resources`:
- Pre-populated with **40 approved official website domains/URLs** (Microsoft Learn, Shows, Credentials, Architecture, ADF, ADLS, Synapse, Fabric, Azure, TechCommunity, GitHub Microsoft/Azure/MicrosoftLearning, Databricks, Spark, Delta, Kafka, Airflow, Iceberg, dbt, Snowflake, Python, Pandas, NumPy, OpenAI Docs, OpenAI Agents SDK, Hugging Face, LangChain, MCP, PyTorch, TensorFlow, FastAPI, GitHub Docs, Docker, Terraform, Azure DevOps, OpenTelemetry).
- **Configurable Registry**: Add new approved official websites or enable/disable existing domains directly in the UI.
- **HTTPX `robots.txt`-Compliant Verifier**: Clicking **Verify Live (HTTPX)** checks the domain's `robots.txt` via `urllib.robotparser`, performs a polite `HEAD`/`GET` reachability check, and records the HTTP status and `last_verified_date`.

---

## 7. Microsoft & Databricks Certification Hub

Accessible at `/certifications`:
- **Active Exams**: `DP-700`, `DP-600`, `DP-900`, `AI-901`, `AI-103`, `AI-200`, `AI-300`, `AZ-305`, `PL-300`, `GH-300`, `AB-100`, plus `DBX-DE-ASSOC`, `DBX-DE-PRO`, and `DBX-GENAI`.
- **Retired Exams (Clearly Labeled as Historical Resources with Replacement Links)**:
  - `DP-203` (Retired March 31, 2025) &rarr; **Replaced by `DP-700`**
  - `AI-900` (Retired June 30, 2026) &rarr; **Replaced by `AI-901`**
  - `AI-102` (Retired June 30, 2026) &rarr; **Replaced by `AI-103`**
  - `AZ-204` (Retired July 31, 2026) &rarr; **Replaced by `AI-200`**
- Interactive **Skills Measured** checklists persisted in SQLite, official study guides, practice assessments, recommended YouTube playlists, practical labs, and linked roadmap days.

---

## 8. Personalized 35-Day Roadmap (3 Hours/Day)

Accessible at `/roadmap`:
- **Week 1 (Days 1–7)**: Data Engineering Foundations, SQL/Python, Modeling, ADLS Gen2 & ADF
- **Week 2 (Days 8–14)**: Databricks, Spark, Delta Lake, Microsoft Fabric & Modern Data Stack
- **Week 3 (Days 15–21)**: AI/ML Fundamentals, Microsoft Foundry & Enterprise RAG
- **Week 4 (Days 22–28)**: Agentic AI, MCP, Agent Frameworks & Production LLMOps
- **Week 5 (Days 29–35)**: Forward Deployed Engineering, FastAPI/Docker/Terraform & Capstone Launch

Each day breaks down into three 60-minute blocks (Video, Deep Dive, Architecture/Lab), tracks hours logged, links directly to modules and certifications, and stores daily study notes. Daily target hours can be customized in `/settings`.

---

## 9. REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/dashboard` | Live readiness, track mastery, and weekly velocity metrics |
| `PATCH` | `/api/modules/{module_slug}` | Update module completion, quiz score, and notes |
| `PATCH` | `/api/videos/{video_id}` | Update video watch progress (`0-100`), seconds, completion, bookmark |
| `GET` | `/api/youtube/search` | Search YouTube Data API v3 (or curated fallback) |
| `POST` | `/api/videos/save` | Save a discovered YouTube video/playlist to SQLite |
| `PATCH` | `/api/roadmap/{day_number}` | Update day completion, hours logged, and notes |
| `POST` | `/api/certifications/{code}/skill` | Toggle certification skill checkbox & recalculate readiness |
| `POST` | `/api/resources/{resource_id}/bookmark` | Toggle bookmark on a learning resource |
| `POST` | `/api/resources/{resource_id}/verify` | Verify resource URL via `robots.txt`-compliant HTTPX check |
| `POST` | `/api/sources` | Add a new approved official source domain |
| `POST` | `/api/sources/{source_id}/toggle` | Enable/disable an approved source |
| `POST` | `/api/settings` | Save YouTube API key, daily hours target, and learner name |
| `POST` | `/api/settings/reseed` | Reset and repopulate database from seed definitions |
| `GET` | `/api/export-progress` | Export progress snapshot as JSON |

---

## 10. Configuration & Environment Variables

| Variable | Default | Description |
| :--- | :--- | :--- |
| `ACADEMY_HOST` | `127.0.0.1` | Bind host for Uvicorn |
| `ACADEMY_PORT` | `8000` | Bind port for Uvicorn |
| `ACADEMY_DATABASE_URL` | `sqlite:///.../academy.db` | SQLAlchemy database connection URL |
| `YOUTUBE_API_KEY` | `""` | Optional YouTube Data API v3 key (can also be set in `/settings`) |

---

## 11. Running Tests

Run the full automated test suite with:

```bash
pytest -v
```

Tests run against an isolated temporary SQLite database (`tests/conftest.py`) and mock external HTTP requests using `httpx.MockTransport`, so your local `academy.db` is never modified during testing.
