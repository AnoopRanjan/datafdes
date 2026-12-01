"""Seed data for Learning Track 3 — Forward Deployed Engineering."""

FDE_TRACK = {
    "slug": "forward-deployed-engineering",
    "name": "Forward Deployed Engineering",
    "tagline": "Customer-Facing Architecture, Rapid Prototyping & Production Enterprise Delivery",
    "description": (
        "Transform 13.5 years of .NET, Azure, and technical leadership into elite Forward Deployed Engineering, "
        "AI Solution Architecture, and Technical Advisory mastery — turning ambiguous enterprise customer problems "
        "into working, production-hardened Data & AI systems."
    ),
    "icon": "bi-rocket-takeoff-fill",
    "color": "#10b981",
    "order_index": 3,
}

FDE_MODULES = [
    {
        "slug": "fde-fundamentals",
        "title": "Forward Deployed Engineering Fundamentals & Discovery",
        "subtitle": "FDE Responsibilities, FDE vs Architect/SWE/Consultant, Customer-Facing Discovery, Feasibility & Stakeholder Alignment",
        "order_index": 1,
        "difficulty": "Principal / FDE",
        "estimated_hours": 5.0,
        "topics": [
            "Forward Deployed Engineering (FDE) Responsibilities",
            "FDE vs Solution Architect vs Software Engineer vs Technical Consultant",
            "Customer-Facing Engineering Mindset",
            "Technical Discovery & Domain Immersion",
            "Business Problem Identification (KPIs vs Symptoms)",
            "Requirements Gathering & Constraints Mapping",
            "Stakeholder Management (C-Suite, Security, Ops, Users)",
            "Technical Feasibility Assessment & Time-Boxed Spikes",
        ],
        "architect_bridge": (
            "Your 13.5 years leading .NET enterprise modernizations already honed your client empathy and architecture instincts. "
            "An **FDE** fuses **hands-on builder speed** with **executive consulting clarity**: unlike a pure Solution Architect (who may stop at diagrams) "
            "or a core Software Engineer (insulated from customer ambiguity), an FDE embeds directly with the customer's operators, writes production code "
            "on-site/remotely to unblock real workflows in days, and feeds platform gaps back to product engineering."
        ),
        "content_sections": [
            {
                "heading": "1. Role Boundaries & Why Enterprises Pay for FDEs",
                "body": (
                    "Compare the four roles clearly: **Software Engineer** builds reusable core product features against defined tickets; "
                    "**Solution Architect** designs target enterprise blueprints and compliance boundaries; **Technical Consultant** advises and configures "
                    "implementations across projects; **Forward Deployed Engineer (FDE)** embeds into high-stakes customer environments to bridge the 'last mile' — "
                    "integrating messy customer data, building custom connectors/agents, proving business value rapidly, and hardening the pilot into production."
                ),
                "bullets": [
                    "First 48 Hours Rule: Spend day 1 shadowing actual end-users and inspecting real schemas/APIs before proposing an architecture.",
                    "Separate stated solution requests ('We want a chatbot') from underlying business problems ('Field engineers spend 45 mins/ticket searching 12 PDF manuals').",
                ],
            },
            {
                "heading": "2. Structured Technical Discovery & Feasibility Assessment",
                "body": (
                    "Run a 5-pillar discovery checklist: (1) **Business Metric** (hours saved, margin, SLA), (2) **Data Reality** (access, freshness, PII, dirty keys), "
                    "(3) **Security & Network Topology** (Private Link, Entra ID, firewall rules), (4) **Integration Surface** (REST, SAP RFC, SQL CDC, SharePoint), "
                    "and (5) **Operational Ownership** (who gets paged at 2 AM?). Validate risky assumptions with a 48-hour **time-boxed technical spike**."
                ),
                "bullets": [
                    "Red Flag Detection: Never commit to a timeline before verifying live credentials and sample data quality in the customer's sandbox.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "FDE 48-Hour Data & Feasibility Discovery Probe (Python)",
                "language": "python",
                "code": (
                    "import httpx\n\n"
                    "def assess_customer_api_feasibility(base_url: str, token: str) -> dict:\n"
                    "    \"\"\"Quickly verify latency, pagination, and schema readiness during technical discovery.\"\"\"\n"
                    "    headers = {'Authorization': f'Bearer {token}'}\n"
                    "    with httpx.Client(timeout=10.0) as client:\n"
                    "        resp = client.get(f'{base_url}/health', headers=headers)\n"
                    "        return {\n"
                    "            'status_code': resp.status_code,\n"
                    "            'elapsed_ms': round(resp.elapsed.total_seconds() * 1000, 1),\n"
                    "            'rate_limit_remaining': resp.headers.get('X-RateLimit-Remaining', 'unknown'),\n"
                    "        }"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Ask[Customer Request: 'Build AI Dashboard'] --> Shadow[Shadow Operators & Inspect Data]\n"
            "    Shadow --> Root[Identify True Bottleneck & KPI]\n"
            "    Root --> Spike[48h Feasibility Spike on Live Sample]\n"
            "    Spike -->|Go| MVP[7-Day Vertical Slice Prototype]\n"
            "    Spike -->|Blocker Found| Mitigate[Escalate Security / Schema Fix Early]"
        ),
        "fde_case_study": {
            "title": "Customer Problem -> Working Solution: Manufacturing ERP Blind Spot",
            "customer_profile": "Global Industrial Equipment Manufacturer (14 plants, legacy on-prem SQL ERP + .NET warehouse apps)",
            "business_problem": (
                "VP of Supply Chain requested 'an AI forecasting platform' because planners missed stockouts by 5 days. "
                "Initial discovery revealed the real blocker: planners waited 72 hours for manual CSV exports across 3 regional ERP instances "
                "with inconsistent SKU codes."
            ),
            "discovery_findings": [
                "On-prem SQL Server 2016 behind strict outbound-only firewall; no direct cloud DB peering allowed.",
                "Regional plants used different SKU prefixes ('US-104' vs '104-A'), breaking naive joins.",
                "Planners trusted Excel/Power BI views, not a brand-new standalone portal.",
            ],
            "working_solution": (
                "Within 5 days, the FDE deployed a **Self-Hosted Integration Runtime** inside the plant DMZ pulling incremental SQL views to **ADLS Gen2**, "
                "authored a **PySpark/Delta Silver canonical SKU mapping table** in Databricks/Fabric, exposed a **FastAPI REST lookup + anomaly alert endpoint**, "
                "and surfaced live stockout risk directly inside **Power BI Direct Lake** with automated Teams alerts."
            ),
            "outcome": "Cut inventory reporting latency from 72 hours to 15 minutes and prevented \$1.4M in expedited air-freight penalties in Q1.",
        },
        "quiz_questions": [
            {
                "question": "How does a Forward Deployed Engineer (FDE) differ most sharply from a traditional Enterprise Solution Architect?",
                "options": [
                    "FDEs never speak with business stakeholders",
                    "FDEs embed directly with customer teams and write production integration/prototype code to prove and land working solutions rapidly",
                    "FDEs only manage payroll databases",
                    "FDEs avoid cloud deployments",
                ],
                "answer_index": 1,
                "explanation": "FDEs combine architectural judgment with hands-on rapid engineering directly inside customer workflows.",
            },
        ],
        "related_certifications": ["AZ-305", "AI-901", "AB-100"],
    },
    {
        "slug": "solution-architecture-consulting",
        "title": "Solution Architecture, ADRs & Enterprise Technical Advisory",
        "subtitle": "Business-to-Tech Translation, ADRs, NFRs, Trade-Offs, TCO/ROI, Build vs Buy, Proposals, Workshops & Mentoring",
        "order_index": 2,
        "difficulty": "Principal / Advisor",
        "estimated_hours": 5.5,
        "topics": [
            "Translating Business Problems into Technical Solutions",
            "Enterprise Architecture Design & Reference Patterns",
            "Architecture Decision Records (ADRs)",
            "Functional & Non-Functional Requirements (NFRs: SLA, RTO/RPO, Latency)",
            "Technology Selection & Architecture Trade-Offs",
            "Cost-Benefit Analysis (TCO & ROI Modeling)",
            "Build vs Buy vs Composable Decisions",
            "Technical Proposal Preparation & Executive Storytelling",
            "Architecture Presentations, Customer Workshops & Corporate Training",
            "Technical Mentoring for Customer Engineering Teams",
        ],
        "architect_bridge": (
            "Executive advisory rewards structured clarity over jargon. Translate 'we need 99.95% uptime, <2s P95 RAG latency, and SOC2 isolation' "
            "into quantifiable **NFRs**, document every controversial choice in a lightweight 1-page **Architecture Decision Record (ADR)**, and frame "
            "**Build vs Buy** around differentiated IP versus commodity undifferentiated heavy lifting."
        ),
        "content_sections": [
            {
                "heading": "1. Writing High-Impact ADRs & Quantifying Trade-Offs",
                "body": (
                    "Every enterprise architecture choice has trade-offs (cost vs latency, SaaS simplicity vs PaaS control, single-cloud vs multi-cloud portability). "
                    "Record decisions in **ADRs** (`Context -> Options Considered -> Decision -> Consequences -> Revisit Trigger`) stored right in the customer's Git repo. "
                    "When leading **Customer Workshops**, use C4 diagrams (Context, Container, Component) and live whiteboarding to align Security, Data, and App teams in 90 minutes."
                ),
                "bullets": [
                    "NFR Checklist: Availability (99.9% vs 99.99%), RPO/RTO, Data Residency, Token/Query Throughput, Audit Retention, Cost Ceiling.",
                    "Build vs Buy Rule: Buy commodity infrastructure (Azure AI Search, Fabric, APIM); Build domain-specific workflows, evaluation suites, and custom integrations.",
                ],
            },
            {
                "heading": "2. Cost-Benefit Analysis, Technical Proposals & Mentoring",
                "body": (
                    "C-level sponsors approve budgets when **TCO** (compute, tokens, storage, engineering FTEs) is paired with conservative **ROI** "
                    "(hours reclaimed x loaded rate, error reduction, revenue lift). Structure Technical Proposals as: Executive Summary -> Current Pain -> Target Architecture -> "
                    "Phased Delivery (Phase 1 Pilot 30d -> Phase 2 Prod 60d) -> Risk Register -> Pricing/TCO. Close engagements by mentoring customer engineers through pair-programming and workshops."
                ),
                "bullets": [
                    "Always include a 'Do Nothing / Status Quo Cost' baseline in ROI models.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Enterprise Architecture Decision Record (ADR) Template (Markdown)",
                "language": "markdown",
                "code": (
                    "# ADR-004: Hybrid RAG on Azure AI Search + Microsoft Foundry vs Custom Fine-Tuning\n"
                    "- **Status:** Accepted\n"
                    "- **Context:** Legal analysts query 180k changing policy PDFs; answers require exact clause citations and Entra group ACLs.\n"
                    "- **Options:** (1) Fine-tune open LLM monthly, (2) Microsoft Foundry GPT-4o + Azure AI Search Hybrid/ACL RAG.\n"
                    "- **Decision:** Option 2. Fine-tuning cannot enforce real-time document ACLs or guarantee zero-hallucination clause citations.\n"
                    "- **Consequences:** Requires Document Intelligence ingestion pipeline; enables instant document revocation and <1.8s P95 retrieval."
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart TD\n"
            "    Biz[Business Objective & ROI Target] --> NFR[Define NFRs: SLA / Security / Budget]\n"
            "    NFR --> Options[Evaluate 2-3 Viable Architectures]\n"
            "    Options --> Matrix[Trade-Off & TCO Comparison]\n"
            "    Matrix --> ADR[Publish ADR + C4 Diagram]\n"
            "    ADR --> Workshop[Executive & Security Sign-Off Workshop]"
        ),
        "fde_case_study": {
            "title": "Customer Problem -> Working Solution: Build vs Buy AI Knowledge Assistant",
            "customer_profile": "Regulated Healthcare Payer (4,200 claims adjudicators, strict HIPAA/BAA compliance)",
            "business_problem": (
                "Leadership was split: Procurement pushed a \$600k/yr third-party SaaS AI vendor; internal engineers wanted to build everything from scratch "
                "using open-source GPUs on VMs. Paralysis delayed automation by 6 months."
            ),
            "discovery_findings": [
                "SaaS vendor lacked Azure Private Link and could not integrate custom claims-adjudication rules in their legacy .NET claims engine.",
                "Self-hosting GPUs on VMs required 2 dedicated MLOps SREs (\$420k/yr) and failed HIPAA audit readiness timelines.",
            ],
            "working_solution": (
                "As Technical Advisor, you facilitated a 2-hour C4 workshop, authored **ADR-001 (Composable PaaS Build)** comparing 3-year TCO (\$1.8M SaaS vs \$1.35M self-hosted GPU vs \$490k Managed PaaS), "
                "and delivered a working **Microsoft Foundry + Azure AI Search (Private Endpoint) + FastAPI claims-tool bridge** MVP in 10 days proving 94% citation accuracy."
            ),
            "outcome": "Unanimous CIO + CISO sign-off; saved \$1.3M over 3 years while cutting average claim lookup time by 62%.",
        },
        "quiz_questions": [
            {
                "question": "What is the primary purpose of an Architecture Decision Record (ADR)?",
                "options": [
                    "To replace unit tests",
                    "To capture the context, alternatives evaluated, final architectural choice, and trade-offs concisely for future teams",
                    "To store database passwords",
                    "To render CSS stylesheets",
                ],
                "answer_index": 1,
                "explanation": "ADRs create durable architectural memory explaining *why* a decision was made and what trade-offs were accepted.",
            },
        ],
        "related_certifications": ["AZ-305", "AB-731", "AB-100"],
    },
    {
        "slug": "fde-engineering-implementation",
        "title": "FDE Engineering Implementation: FastAPI, Integration, Docker, Terraform & CI/CD",
        "subtitle": "Python Enterprise Integration, FastAPI, REST Auth, Rapid PoC-to-MVP, Git/GitHub, Docker, Terraform, Azure DevOps & Monitoring",
        "order_index": 3,
        "difficulty": "Senior / Principal",
        "estimated_hours": 6.5,
        "topics": [
            "Python for Enterprise Integration (.NET to Python Patterns)",
            "FastAPI High-Performance Async APIs & Pydantic",
            "REST APIs & Enterprise Authentication (Entra ID JWT / Managed Identity)",
            "Enterprise System Integration (Webhooks, Queues, Legacy .NET Bridges)",
            "Rapid Prototyping: PoC vs MVP Discipline",
            "Git, GitHub Workflows & GH-300 AI-Assisted Engineering",
            "Docker Multi-Stage Containerization",
            "Terraform Infrastructure-as-Code Fundamentals",
            "CI/CD with GitHub Actions & Azure DevOps",
            "Cloud Deployment (Azure Container Apps / AKS)",
            "Application Monitoring (OpenTelemetry / App Insights) & Troubleshooting",
            "API & Pipeline Performance Optimization",
        ],
        "architect_bridge": (
            "Transitioning from ASP.NET Core / C# to Python **FastAPI** is remarkably intuitive: Pydantic models mirror C# Data Annotations/Records, "
            "`Depends()` mirrors ASP.NET Dependency Injection, OpenAPI/Swagger is auto-generated just like Swashbuckle, and `async def` mirrors `async/await Task<T>`. "
            "Pair FastAPI with multi-stage **Docker** images, **Terraform** Azure landing zones, and **GitHub Actions / Azure DevOps** pipelines to ship PoCs that graduate cleanly into MVPs."
        ),
        "content_sections": [
            {
                "heading": "1. FastAPI, Entra ID Auth & Enterprise Integration",
                "body": (
                    "Build customer integration middleware in **FastAPI** using strict Pydantic v2 schemas, async `httpx` clients (never blocking `requests` inside `async def`), "
                    "and structured error envelopes. Secure endpoints with **Microsoft Entra ID JWT validation** or Azure APIM gateway headers, and call downstream Azure SQL, "
                    "Databricks SQL, or Microsoft Foundry via **Managed Identity**."
                ),
                "bullets": [
                    "PoC vs MVP Rule: A PoC validates technical feasibility in 3–5 days; an MVP adds auth, tests, Docker, IaC, logging, and error handling so real users can pilot safely.",
                ],
            },
            {
                "heading": "2. Docker, Terraform, CI/CD & Production Observability",
                "body": (
                    "Package services in slim non-root **Docker** containers (`python:3.12-slim`) deployed to **Azure Container Apps** for serverless autoscaling. "
                    "Provision all Azure resources reproducibly with **Terraform** (remote state in Azure Storage with state locking). Automate `pytest` + `ruff` + `docker build` + "
                    "`terraform plan/apply` in **Azure DevOps** or **GitHub Actions**, and instrument every request with **OpenTelemetry** correlation IDs."
                ),
                "bullets": [
                    "Troubleshooting Production: Check `/health` readiness probes, OpenTelemetry distributed trace spans, 429 downstream throttling, and connection pool exhaustion first.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Production FastAPI Integration Endpoint + Terraform Container App Snippet",
                "language": "python",
                "code": (
                    "from fastapi import APIRouter, Depends, HTTPException\n"
                    "from pydantic import BaseModel, Field\n"
                    "import httpx\n\n"
                    "router = APIRouter(prefix='/api/v1/scoring', tags=['Enterprise Integration'])\n\n"
                    "class RiskRequest(BaseModel):\n"
                    "    customer_id: str = Field(min_length=3)\n"
                    "    transaction_usd: float = Field(gt=0)\n\n"
                    "@router.post('/evaluate')\n"
                    "async def evaluate_risk(payload: RiskRequest):\n"
                    "    # Async non-blocking bridge to Databricks Model Serving / Foundry\n"
                    "    async with httpx.AsyncClient(timeout=5.0) as client:\n"
                    "        # Placeholder illustrating clean timeout + structured mapping\n"
                    "        return {'customer_id': payload.customer_id, 'risk_band': 'LOW', 'score': 0.08}"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Git[GitHub / Azure Repos PR] --> CI[CI: Pytest + Security Scan + Docker Build]\n"
            "    CI --> TF[Terraform Plan/Apply Azure Infra]\n"
            "    TF --> ACA[Azure Container Apps: FastAPI Bridge]\n"
            "    Legacy[.NET Core Banking API] -->|REST + Entra JWT| ACA\n"
            "    ACA -->|Async HTTPX| DBX[Databricks / Microsoft Foundry]\n"
            "    ACA --> OTel[OpenTelemetry -> App Insights]"
        ),
        "fde_case_study": {
            "title": "Customer Problem -> Working Solution: Real-Time Credit Scoring Bridge",
            "customer_profile": "Mid-Size FinTech Lender running core loan origination on .NET 8 / Azure SQL",
            "business_problem": (
                "Data Science built a Python fraud/credit model in Databricks, but the .NET loan origination API had no low-latency, "
                "auditable way to score applications during checkout under 200ms with fallback if the ML endpoint degraded."
            ),
            "discovery_findings": [
                "Direct Databricks workspace tokens could not be embedded in the .NET frontend service.",
                "Required sub-200ms P95 SLA, circuit-breaker fallback to deterministic rules, and full audit trail in SQL.",
            ],
            "working_solution": (
                "The FDE built a containerized **FastAPI Async Integration Gateway** with Pydantic validation, **Entra Managed Identity** auth, "
                "`httpx` connection pooling + 150ms timeout circuit breaker falling back to rules, **OpenTelemetry** latency tracing, **Terraform** Azure Container Apps IaC, "
                "and an **Azure DevOps** CI/CD pipeline with automated `pytest` load checks."
            ),
            "outcome": "Deployed to production in 14 days; 118ms P95 scoring latency and 100% checkout availability during model upgrades.",
        },
        "quiz_questions": [
            {
                "question": "Why should you prefer `httpx.AsyncClient` over synchronous `requests.get()` inside a FastAPI `async def` route?",
                "options": [
                    "requests does not support JSON",
                    "Synchronous I/O blocks the ASGI event loop thread, destroying concurrent throughput",
                    "httpx automatically writes Terraform scripts",
                    "FastAPI forbids async functions",
                ],
                "answer_index": 1,
                "explanation": "Blocking synchronous calls inside `async def` stall the single event loop worker handling concurrent connections.",
            },
        ],
        "related_certifications": ["AI-200", "GH-300", "AZ-305"],
    },
    {
        "slug": "customer-delivery-advisory",
        "title": "Customer Delivery, Production Readiness & Technical Advisory",
        "subtitle": "Onboarding, Demos, Pilots, Customer Deployment, Risk Management, PRR, Governance, Handover & Adoption",
        "order_index": 4,
        "difficulty": "Principal / Advisor",
        "estimated_hours": 5.0,
        "topics": [
            "Customer Onboarding & Environment Readiness",
            "High-Impact Solution Demonstrations",
            "Pilot Implementation & Exit Criteria",
            "Customer Environment Deployment (Landing Zones & Private Link)",
            "Technical Risk Management & Mitigation Registers",
            "Customer Success Metrics & Adoption Telemetry",
            "Production Readiness Reviews (PRR)",
            "Architecture Governance & Guardrails",
            "Solution Documentation & Runbooks",
            "Knowledge Transfer, Technical Handover & Adoption Strategies",
        ],
        "architect_bridge": (
            "The final 20% of enterprise delivery determines whether a project becomes a showcase reference or shelfware. "
            "Drawing on your leadership background, you turn 'cool demos' into governed customer assets via **Production Readiness Reviews (PRR)**, "
            "observable **Customer Success KPIs**, live **operator enablement**, and zero-dependency **Technical Handover Runbooks**."
        ),
        "content_sections": [
            {
                "heading": "1. Demos, Pilots & Customer Environment Deployment",
                "body": (
                    "Tailor **Solution Demonstrations** to the audience: show business ROI and live exception resolution in the first 3 minutes for executives, "
                    "then drill into lineage, RBAC, and latency traces for engineers. Define quantitative **Pilot Exit Criteria** upfront (e.g., '>=90% precision on 200 test cases, "
                    "<2s P95 latency, zero Sev-1 incidents over 14 days'). Deploy into customer Azure landing zones using Private Endpoints, Key Vault, and Entra RBAC."
                ),
                "bullets": [
                    "Technical Risk Register: Track Likelihood x Impact for data drift, vendor throttling, schema breaks, and compliance sign-off delays weekly.",
                ],
            },
            {
                "heading": "2. Production Readiness Review (PRR), Handover & Adoption",
                "body": (
                    "Before go-live, execute a formal **PRR**: verify backup/restore drills, alerting runbooks, rate-limit failover, PII logging redaction, and cost alerts. "
                    "Ensure lasting **Customer Adoption** through champions cohorts, in-workflow telemetry (measuring active weekly users and override rates), "
                    "and structured **Knowledge Transfer** (architecture walkthroughs, recorded labs, and L1/L2 support playbooks)."
                ),
                "bullets": [
                    "A handover succeeds only when the customer's engineers run a simulated incident drill without the FDE touching the keyboard.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Production Readiness Review (PRR) Automated Gate Checklist (YAML)",
                "language": "yaml",
                "code": (
                    "production_readiness_review:\n"
                    "  security:\n"
                    "    - private_endpoints_enabled: true\n"
                    "    - managed_identity_zero_secrets: true\n"
                    "    - content_safety_prompt_shields: true\n"
                    "  reliability:\n"
                    "    - multi_region_ai_gateway_failover: true\n"
                    "    - automated_eval_regression_pass_rate: '>= 0.92'\n"
                    "  operations:\n"
                    "    - opentelemetry_alerts_routed_to_oncall: true\n"
                    "    - customer_runbook_and_l2_drill_completed: true"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Onboard[Customer Onboarding & Landing Zone] --> Pilot[Time-Boxed Pilot + Exit KPIs]\n"
            "    Pilot --> PRR[Production Readiness Review]\n"
            "    PRR -->|Pass| Prod[Multi-Region Production Rollout]\n"
            "    Prod --> Adopt[Adoption Telemetry & Champions Program]\n"
            "    Adopt --> KT[Knowledge Transfer & Incident Drill Handover]"
        ),
        "fde_case_study": {
            "title": "Customer Problem -> Working Solution: Stalled Retail AI Pilot -> Global Production Rollout",
            "customer_profile": "Multinational Retail Enterprise (3,500 store managers across North America & EU)",
            "business_problem": (
                "An earlier vendor delivered a promising store-operations AI assistant pilot in 10 stores, but the rollout stalled for 4 months "
                "because IT Ops refused production sign-off (no cost caps, no EU data residency, no runbook, and 40% manager drop-off after week 2)."
            ),
            "discovery_findings": [
                "Pilot used a single US OpenAI key shared by all stores with zero telemetry or PII redaction.",
                "Store managers abandoned the tool because answers took 9 seconds and lacked store-specific inventory context.",
            ],
            "working_solution": (
                "You led a structured **Production Readiness Review**, split deployments into US & EU **Data Zone Standard + APIM AI Gateway** endpoints, "
                "wired **Fabric Real-Time Inventory Shortcuts** to cut context fetch latency to 1.4s, built an **Adoption & Cost Telemetry Dashboard**, "
                "authored L1/L2 support runbooks, and ran a live regional incident-failover drill with the customer's SRE team."
            ),
            "outcome": "Approved by InfoSec & Ops in 3 weeks; scaled to 3,500 stores with 78% weekly active manager retention.",
        },
        "quiz_questions": [
            {
                "question": "What proves that technical handover and knowledge transfer to a customer engineering team truly succeeded?",
                "options": [
                    "Sending a 100-page PDF attachment on the last day",
                    "Customer engineers independently deploying updates and resolving a simulated incident drill using the runbooks",
                    "Disabling monitoring alerts",
                    "Removing automated tests",
                ],
                "answer_index": 1,
                "explanation": "Operational independence verified through live walkthroughs and incident drills confirms real knowledge transfer.",
            },
        ],
        "related_certifications": ["AZ-305", "AI-300", "AB-731"],
    },
]
