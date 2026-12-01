"""Seed data for Learning Track 2 — Artificial Intelligence."""

AI_TRACK = {
    "slug": "artificial-intelligence",
    "name": "Artificial Intelligence",
    "tagline": "Microsoft Foundry, Enterprise RAG, Agentic AI, MCP & Production LLMOps",
    "description": (
        "Architect production Generative AI, Retrieval-Augmented Generation, and Multi-Agent systems "
        "using Microsoft Foundry, Azure OpenAI, Azure AI Search, Semantic Kernel, LangGraph, MCP, "
        "and enterprise LLMOps governance."
    ),
    "icon": "bi-cpu-fill",
    "color": "#8b5cf6",
    "order_index": 2,
}

AI_MODULES = [
    {
        "slug": "ai-ml-fundamentals",
        "title": "AI, Machine Learning, LLMs & Prompt Engineering",
        "subtitle": "AI/ML/DL/NLP, Supervised vs Unsupervised, Transformers, Tokens, Context Windows, Embeddings, Inference & Evaluation",
        "order_index": 1,
        "difficulty": "Architect / Senior",
        "estimated_hours": 5.0,
        "topics": [
            "Artificial Intelligence, ML, Deep Learning & NLP",
            "Supervised vs Unsupervised Learning",
            "Generative AI & Large Language Models (LLMs)",
            "Transformer Architecture & Self-Attention",
            "Tokens, Context Windows & KV Cache",
            "Embeddings & Vector Similarity",
            "Model Inference (TTFT, TPOT, Streaming, Temperature)",
            "Model Evaluation (Benchmarks, LLM-as-a-Judge)",
            "Advanced Prompt Engineering (System, Few-Shot, CoT, Structured)",
        ],
        "architect_bridge": (
            "As a senior .NET/Azure architect, treat LLMs as **probabilistic reasoning engines** behind deterministic software guardrails. "
            "Instead of `if/else` business rules for unstructured text, you design context pipelines: **tokens** determine latency and cost, "
            "**embeddings** map semantic meaning into dense floating-point vectors (`1536` or `3072` dims), and **structured outputs** enforce "
            "strict JSON schemas so downstream C#/Python microservices remain deterministic."
        ),
        "content_sections": [
            {
                "heading": "1. AI Taxonomy & Transformer Foundations",
                "body": (
                    "**Artificial Intelligence** encompasses rule-based and learned systems; **Machine Learning** learns patterns from data "
                    "(**Supervised**: classification/regression on labeled sets like churn prediction; **Unsupervised**: clustering/anomaly detection). "
                    "**Deep Learning** stacks multi-layer neural networks; **NLP** and **Generative AI** are powered by **Transformers**, which use "
                    "self-attention to weigh relationships across all tokens in a **context window** simultaneously."
                ),
                "bullets": [
                    "Tokens (~4 chars / 0.75 words in English): Input + output tokens govern both API billing and quadratic/KV-cache memory latency.",
                    "Embeddings: Dense vector representations where cosine similarity or dot product quantifies semantic closeness regardless of exact keywords.",
                ],
            },
            {
                "heading": "2. Inference Dynamics, Evaluation & Prompt Engineering",
                "body": (
                    "Architects measure **Time to First Token (TTFT)** for perceived UI responsiveness (improved via streaming SSE) and **Tokens Per Second (TPS)** "
                    "for throughput. Evaluate models rigorously before production using golden datasets, exact-match/tool-call accuracy, and **LLM-as-a-Judge** "
                    "rubrics rather than 'vibes'."
                ),
                "bullets": [
                    "Prompt Engineering Stack: Role/System Prompt -> Grounding Context -> Few-Shot Examples -> Explicit Output Schema -> Delimiters against untrusted input.",
                    "Use reasoning models (o-series) for multi-step planning/coding; use fast frontier/SLM models (GPT-4o-mini, Phi-4) for high-volume extraction/routing.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Cosine Similarity Search with NumPy Embeddings",
                "language": "python",
                "code": (
                    "import numpy as np\n\n"
                    "def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:\n"
                    "    denom = np.linalg.norm(a) * np.linalg.norm(b)\n"
                    "    return float(np.dot(a, b) / denom) if denom else 0.0\n\n"
                    "query_vec = np.array([0.82, 0.14, 0.55])\n"
                    "doc_vec = np.array([0.79, 0.18, 0.58])\n"
                    "print(f'Semantic similarity: {cosine_similarity(query_vec, doc_vec):.4f}')"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Input[User Query + System Prompt] --> Tok[Tokenizer]\n"
            "    Tok --> Attn[Transformer Self-Attention Layers]\n"
            "    Attn --> Inference[Autoregressive Token Streaming]\n"
            "    Inference --> Eval[Automated Eval & Guardrails]"
        ),
        "decision_matrix": [
            {
                "scenario": "Predict numeric house price or customer churn from tabular history",
                "recommended": "Classical Supervised ML (XGBoost / LightGBM)",
                "rationale": "Orders of magnitude cheaper, faster, and more accurate on structured tabular data than an LLM.",
            },
            {
                "scenario": "Extract structured invoice fields, summarize contracts, or synthesize answers",
                "recommended": "Generative AI / LLM + Structured JSON Output",
                "rationale": "Excels at unstructured language understanding without training task-specific NLP models.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which metric best captures how quickly a user sees the beginning of a streamed LLM response?",
                "options": ["Perplexity", "Time to First Token (TTFT)", "Cosine Distance", "Batch Epoch Time"],
                "answer_index": 1,
                "explanation": "TTFT measures latency from request submission until the first output token is emitted.",
            },
        ],
        "related_certifications": ["AI-901", "AI-103", "Databricks Generative AI Engineer Associate"],
    },
    {
        "slug": "microsoft-foundry-azure-ai",
        "title": "Microsoft Foundry & Azure AI Platform",
        "subtitle": "Microsoft Foundry Architecture, Model Catalog, Deployments, Azure OpenAI, Document Intelligence, AI Search, Content Safety & Observability",
        "order_index": 2,
        "difficulty": "Architect",
        "estimated_hours": 5.5,
        "topics": [
            "Microsoft Foundry Architecture (vs Legacy Azure AI Studio / Azure AI Foundry)",
            "Foundry Models & Model Catalog",
            "Model Deployment Options (Standard, Global Standard, PTU)",
            "Azure OpenAI Service",
            "Foundry Tools (Document Intelligence, Speech, Language)",
            "Azure AI Search",
            "Azure AI Content Safety & Guardrails",
            "Model Selection & Benchmarking",
            "Model Evaluation & Tracing",
            "Enterprise AI Application Integration & Observability",
        ],
        "architect_bridge": (
            "**Important Microsoft Terminology Update:** Microsoft initially launched **Azure AI Studio**, evolved it to **Azure AI Foundry**, "
            "and now unifies the enterprise AI platform under **Microsoft Foundry**. Under this umbrella, **Foundry Models** houses Azure OpenAI "
            "plus partner models (Meta Llama, DeepSeek, Mistral, Cohere, Phi); **Foundry Tools** encompasses former *Azure Cognitive Services / Azure AI Services* "
            "(Document Intelligence, formerly *Form Recognizer*; Speech; Language); and **Foundry Control Plane** governs safety, evaluations, and agent observability."
        ),
        "content_sections": [
            {
                "heading": "1. Microsoft Foundry Architecture & Model Deployments",
                "body": (
                    "**Microsoft Foundry** gives enterprises one unified hub/project workspace with Entra ID RBAC, Private Endpoints, Key Vault integration, "
                    "and OpenTelemetry tracing. From the **Model Catalog**, you deploy **Azure OpenAI** (`gpt-4o`, `o3-mini`, `text-embedding-3-large`) or "
                    "open-weights models as serverless APIs or managed compute. Choose **Global Standard** for elastic pay-per-token burst, **Data Zone Standard** "
                    "for regional compliance (EU/US), or **Provisioned Throughput Units (PTUs)** for guaranteed enterprise latency SLAs."
                ),
                "bullets": [
                    "Legacy Name Mapping: Azure Cognitive Services -> Azure AI Services -> Foundry Tools.",
                    "Legacy Name Mapping: Form Recognizer -> Azure AI Document Intelligence (part of Foundry Tools).",
                    "Legacy Name Mapping: Azure Cognitive Search -> Azure AI Search.",
                ],
            },
            {
                "heading": "2. Foundry Tools, AI Search, Content Safety & Observability",
                "body": (
                    "Enterprise apps rarely call an LLM alone. **Document Intelligence** parses complex multi-column PDFs, tables, and handwriting into Markdown; "
                    "**Azure AI Search** indexes chunks with vector + BM25 + semantic ranker; **Content Safety** screens prompts and completions across Hate, Self-Harm, "
                    "Sexual, Violence, and **Prompt Shields** (jailbreak/indirect injection); and **Foundry Observability** tracks token usage, groundedness, and latency."
                ),
                "bullets": [
                    "Authenticate from Python or .NET using `DefaultAzureCredential` (Managed Identity) — never hardcode API keys in production.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Microsoft Foundry / Azure OpenAI Client with Entra ID Managed Identity",
                "language": "python",
                "code": (
                    "from azure.identity import DefaultAzureCredential, get_bearer_token_provider\n"
                    "from openai import AzureOpenAI\n\n"
                    "token_provider = get_bearer_token_provider(\n"
                    "    DefaultAzureCredential(), 'https://cognitiveservices.azure.com/.default'\n"
                    ")\n"
                    "client = AzureOpenAI(\n"
                    "    azure_endpoint='https://my-foundry-resource.openai.azure.com/',\n"
                    "    azure_ad_token_provider=token_provider,\n"
                    "    api_version='2024-10-21',\n"
                    ")\n"
                    "# Use deployment name configured in Microsoft Foundry\n"
                    "resp = client.chat.completions.create(\n"
                    "    model='gpt-4o-enterprise',\n"
                    "    messages=[{'role': 'system', 'content': 'Be concise.'}, {'role': 'user', 'content': 'Summarize SLA.'}],\n"
                    ")"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart TB\n"
            "    App[Enterprise .NET / FastAPI App] -->|Entra ID Token| Safety[Azure AI Content Safety + Prompt Shields]\n"
            "    Safety --> Foundry[Microsoft Foundry Project]\n"
            "    Foundry --> Models[Foundry Models: Azure OpenAI / Llama / Phi]\n"
            "    Foundry --> Tools[Foundry Tools: Document Intelligence / Speech]\n"
            "    Foundry --> Search[Azure AI Search Hybrid Vector Index]\n"
            "    Foundry --> Obs[Foundry Observability & Eval Tracing]"
        ),
        "decision_matrix": [
            {
                "scenario": "Unpredictable pilot traffic, low monthly volume",
                "recommended": "Global Standard / Data Zone Standard (Pay-per-token)",
                "rationale": "Zero fixed commitment; pay only for prompt and completion tokens consumed.",
            },
            {
                "scenario": "Mission-critical 24/7 customer support bot needing strict P95 latency",
                "recommended": "Provisioned Throughput Units (PTUs) + Standard Spillover",
                "rationale": "Reserved model capacity eliminates noisy-neighbor 429 throttling during peak hours.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which current Microsoft product name unifies Azure AI Studio and Azure AI Foundry for building, evaluating, and governing enterprise AI apps and agents?",
                "options": ["Azure Cognitive Hub", "Microsoft Foundry", "Azure ML Classic", "Bing Enterprise Studio"],
                "answer_index": 1,
                "explanation": "Microsoft Foundry is the current unified product name succeeding Azure AI Studio and Azure AI Foundry.",
            },
            {
                "question": "Which deployment tier guarantees reserved token throughput and predictable latency for high-volume enterprise workloads?",
                "options": ["Free Tier", "Provisioned Throughput Units (PTUs)", "Local Browser Cache", "Batch Only"],
                "answer_index": 1,
                "explanation": "PTUs allocate dedicated processing capacity to ensure consistent latency and throughput.",
            },
        ],
        "related_certifications": ["AI-901", "AI-103", "AI-200"],
    },
    {
        "slug": "enterprise-rag",
        "title": "Enterprise Retrieval-Augmented Generation (RAG)",
        "subtitle": "Ingestion, Chunking, Embeddings, Vector DBs, Hybrid Search, Reranking, Grounding, Citations, GraphRAG, Permission-Aware RAG & Evaluation",
        "order_index": 3,
        "difficulty": "Architect",
        "estimated_hours": 6.5,
        "topics": [
            "RAG Architecture & Data Pipeline",
            "Document Ingestion & Layout-Aware Extraction",
            "Document Chunking Strategies",
            "Embedding Generation & Vector Databases",
            "Semantic Search vs Hybrid Search (BM25 + Vector + RRF)",
            "Semantic Reranking (Cross-Encoders)",
            "Grounding & Verifiable Citation Generation",
            "Advanced RAG (Query Rewriting, HyDE, Parent-Child)",
            "GraphRAG for Global Thematic Synthesis",
            "Permission-Aware RAG (Document-Level ACL Trimming)",
            "RAG Evaluation (RAGAS: Faithfulness, Context Recall, Relevance)",
            "Hallucination Mitigation & Enterprise Knowledge Assistants",
        ],
        "architect_bridge": (
            "A naive demo RAG chunks a PDF into 500 characters and calls cosine similarity — and fails miserably in enterprise production "
            "on part numbers (`SKU-9941-B`), multi-page financial tables, and confidential HR permissions. Enterprise RAG is a **data engineering + search problem** "
            "first: layout-aware Document Intelligence parsing, **Hybrid Search** (BM25 keyword + Vector semantic merged via Reciprocal Rank Fusion), "
            "**Semantic Reranking**, **Microsoft Entra ACL security trimming**, and automated **RAGAS evaluation**."
        ),
        "content_sections": [
            {
                "heading": "1. Ingestion, Chunking & Hybrid Search with Reranking",
                "body": (
                    "Convert PDFs/Office docs to structured Markdown preserving headers and tables before chunking. Use **structure-aware / semantic chunking** "
                    "(e.g., 400–800 tokens with 10–15% overlap, keeping table rows intact). Store vectors in **Azure AI Search**, **pgvector**, or **Qdrant**. "
                    "Execute **Hybrid Search** combining dense vector similarity with BM25 lexical matching via **Reciprocal Rank Fusion (RRF)**, then pass top-50 "
                    "candidates through a **Semantic Reranker** cross-encoder to select the best top-5 chunks for the LLM context."
                ),
                "bullets": [
                    "Grounding & Citations: Instruct the model to answer *only* from retrieved `[doc_id]` chunks and emit inline citations; verify quotes programmatically.",
                    "Hallucination Mitigation: Explicitly instruct 'If the answer is not in the retrieved sources, state that you do not know' + run groundedness evals.",
                ],
            },
            {
                "heading": "2. GraphRAG, Permission-Aware RAG & Evaluation",
                "body": (
                    "Standard vector RAG struggles on global corpus questions ('What are the top 5 systemic risks across 10,000 audit reports?'). **GraphRAG** extracts "
                    "entities, relationships, and community summaries into a knowledge graph for multi-hop reasoning. For enterprise security, **Permission-Aware RAG** "
                    "indexes Entra ID group SIDs on every chunk and applies an `OData security filter` *before* vector/hybrid retrieval so unauthorized users never see leaks."
                ),
                "bullets": [
                    "Evaluate continuously on 4 RAG triad metrics: Context Precision, Context Recall, Faithfulness (Groundedness), and Answer Relevance.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Reciprocal Rank Fusion (RRF) for Hybrid BM25 + Vector Search",
                "language": "python",
                "code": (
                    "def reciprocal_rank_fusion(bm25_ids: list[str], vector_ids: list[str], k: int = 60) -> list[tuple[str, float]]:\n"
                    "    scores: dict[str, float] = {}\n"
                    "    for rank, doc_id in enumerate(bm25_ids, start=1):\n"
                    "        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)\n"
                    "    for rank, doc_id in enumerate(vector_ids, start=1):\n"
                    "        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)\n"
                    "    return sorted(scores.items(), key=lambda x: x[1], reverse=True)"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Docs[Enterprise Docs + ACLs] -->|Doc Intelligence| Chunk[Layout-Aware Chunking]\n"
            "    Chunk -->|Embeddings + BM25| Index[(Azure AI Search / Vector DB)]\n"
            "    User[User + Entra Groups] -->|Query Rewrite| Search[Hybrid Search + ACL Filter]\n"
            "    Index --> Search --> Rerank[Semantic Reranker Top-5]\n"
            "    Rerank -->|Grounded Prompt| LLM[Foundry LLM + Citations]\n"
            "    LLM --> Eval[RAGAS Faithfulness Check]"
        ),
        "decision_matrix": [
            {
                "scenario": "Exact SKU/error-code lookups + natural language policy questions",
                "recommended": "Hybrid Search (BM25 + Vector + RRF) + Semantic Reranker",
                "rationale": "Pure vector search misses exact alphanumeric codes; BM25 + Vector captures both precision and semantics.",
            },
            {
                "scenario": "Cross-document thematic synthesis across thousands of reports",
                "recommended": "GraphRAG (Entity Graph + Community Summaries)",
                "rationale": "Hierarchical community summaries answer global dataset questions that top-k chunk retrieval misses.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Why should enterprise RAG systems apply Entra ID ACL filters inside the vector/search query rather than filtering after the LLM generates an answer?",
                "options": [
                    "To make embeddings larger",
                    "To prevent unauthorized documents from ever entering the LLM context window and leaking sensitive information",
                    "To bypass hybrid search",
                    "To disable citations",
                ],
                "answer_index": 1,
                "explanation": "Pre-retrieval security trimming guarantees unauthorized chunks cannot influence or leak through model responses.",
            },
        ],
        "related_certifications": ["AI-103", "AI-901", "Databricks Generative AI Engineer Associate"],
    },
    {
        "slug": "agentic-ai-mcp",
        "title": "Agentic AI, Multi-Agent Systems & Model Context Protocol (MCP)",
        "subtitle": "Agent Architecture, Tool/Function Calling, Structured Outputs, Memory, Orchestration, HITL, MCP, A2A, Semantic Kernel, LangGraph & OpenAI Agents SDK",
        "order_index": 4,
        "difficulty": "Architect / Senior",
        "estimated_hours": 6.5,
        "topics": [
            "AI Agents & ReAct / Plan-Execute Loops",
            "Tool Calling & Function Calling",
            "Structured Outputs (Pydantic / JSON Schema)",
            "Agent Memory (Working, Episodic, Semantic)",
            "Agent Orchestration & Routing",
            "Multi-Agent Systems (Supervisor, Handoff, Swarm)",
            "Human-in-the-Loop (HITL) Approval Gates",
            "Model Context Protocol (MCP): Servers, Tools, Resources",
            "Agent-to-Agent (A2A) Communication",
            "Microsoft Frameworks: Foundry Agent Service & Semantic Kernel",
            "LangChain, LangGraph & OpenAI Agents SDK",
            "Enterprise AI Agent Integration",
        ],
        "architect_bridge": (
            "An **AI Agent** is an LLM running inside a controlled execution loop (`Observe -> Reason -> Act with Tools -> Verify`). "
            "For a .NET/Azure veteran, think of **Model Context Protocol (MCP)** as the 'USB-C / OpenAPI standard for AI tools': instead of writing "
            "bespoke glue code for every agent framework, you expose enterprise SQL, Jira, or Fabric tools once as an **MCP Server**, and any MCP client "
            "(Foundry Agent Service, Semantic Kernel, LangGraph, OpenAI Agents SDK, Copilot) discovers and invokes them securely."
        ),
        "content_sections": [
            {
                "heading": "1. Agent Core Primitives: Tools, Structured Outputs & Memory",
                "body": (
                    "Reliable agents rely on **Function/Tool Calling** (strict typed schemas telling the LLM what actions exist), **Structured Outputs** "
                    "(constrained decoding guaranteeing valid JSON matching a Pydantic/C# DTO), and layered **Memory** (short-term conversation thread state, "
                    "episodic checkpointers like LangGraph state, and long-term semantic vector memory). Always place **Human-in-the-Loop (HITL)** interrupts "
                    "before irreversible mutations (refunds, SQL writes, production deployments)."
                ),
                "bullets": [
                    "Model Context Protocol (MCP): Standardizes Tools (executable actions), Resources (read-only context URIs), and Prompts over stdio or Streamable HTTP.",
                    "Agent-to-Agent (A2A): Enables specialized remote agents across teams/vendors to discover capabilities via Agent Cards and delegate tasks.",
                ],
            },
            {
                "heading": "2. Framework Landscape: Semantic Kernel, LangGraph, Foundry & OpenAI Agents SDK",
                "body": (
                    "Select the right orchestration framework for the customer's stack: **Microsoft Foundry Agent Service** for managed cloud hosting + enterprise RBAC; "
                    "**Semantic Kernel** (and Microsoft Agent Framework) for C#/.NET and Python Microsoft-enterprise shops; **LangGraph** for deterministic cyclic state machines "
                    "with checkpointing and HITL; and **OpenAI Agents SDK** for lightweight Python agent handoffs, guardrails, and native MCP support."
                ),
                "bullets": [
                    "Avoid unbounded autonomous loops in enterprise workflows: enforce `max_iterations`, token budgets, and deterministic state transitions.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Model Context Protocol (MCP) Server Tool Pattern in Python",
                "language": "python",
                "code": (
                    "from pydantic import BaseModel, Field\n\n"
                    "class CustomerLookupInput(BaseModel):\n"
                    "    account_id: str = Field(description='Enterprise customer account ID')\n\n"
                    "def get_customer_health(params: CustomerLookupInput) -> dict:\n"
                    "    \"\"\"MCP-exposed enterprise tool returning SLA and ticket health.\"\"\"\n"
                    "    return {\n"
                    "        'account_id': params.account_id,\n"
                    "        'sla_tier': 'Platinum',\n"
                    "        'open_p1_incidents': 0,\n"
                    "        'health_score': 96,\n"
                    "    }"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart TB\n"
            "    User[Enterprise User] --> Orch[Orchestrator: LangGraph / Foundry Agent / Semantic Kernel]\n"
            "    Orch -->|Delegate| SpecA[Data Analyst Agent]\n"
            "    Orch -->|Delegate| SpecB[Compliance Agent]\n"
            "    SpecA -->|MCP Protocol| MCPSrv[MCP Server: Fabric / SQL / APIs]\n"
            "    SpecB -->|Irreversible Action?| HITL{Human-in-the-Loop Approval}\n"
            "    HITL -->|Approved| Exec[Execute Action + Audit Log]"
        ),
        "decision_matrix": [
            {
                "scenario": "Enterprise .NET/C# team adding AI agents to existing Azure services",
                "recommended": "Microsoft Semantic Kernel + Foundry Agent Service + MCP",
                "rationale": "First-class C#/.NET & Python SDKs, native DI/telemetry, seamless Azure Entra integration.",
            },
            {
                "scenario": "Complex stateful Python workflow with branching, retries & HITL checkpoints",
                "recommended": "LangGraph",
                "rationale": "Explicit state graph edges, persistent thread checkpointing, and native human-interrupts.",
            },
            {
                "scenario": "Rapid Python multi-agent prototype with handoffs and built-in tracing",
                "recommended": "OpenAI Agents SDK",
                "rationale": "Minimal boilerplate for agent handoffs, input/output guardrails, and MCP tool consumption.",
            },
        ],
        "quiz_questions": [
            {
                "question": "What problem does the Model Context Protocol (MCP) solve for enterprise AI architectures?",
                "options": [
                    "It trains foundation models from scratch",
                    "It provides a standardized protocol for connecting AI agents/clients to external tools, data sources, and prompts",
                    "It replaces HTTPS with FTP",
                    "It compresses Parquet files",
                ],
                "answer_index": 1,
                "explanation": "MCP decouples tool integrations from specific agent frameworks via a universal client-server protocol.",
            },
            {
                "question": "When should an agentic workflow require a Human-in-the-Loop (HITL) checkpoint?",
                "options": [
                    "Before every read-only search query",
                    "Before high-impact or irreversible actions such as financial transfers, data deletions, or external customer emails",
                    "Only during unit tests",
                    "Never, if temperature is 0",
                ],
                "answer_index": 1,
                "explanation": "HITL gates mitigate autonomous agent errors before costly or irreversible state mutations.",
            },
        ],
        "related_certifications": ["AI-103", "AI-200", "AI-300", "GH-300"],
    },
    {
        "slug": "ai-architecture-llmops",
        "title": "Enterprise AI Solution Architecture & Production LLMOps",
        "subtitle": "Model Routing, AI Gateways (APIM), Responsible AI, Prompt Injection Defense, Privacy, Cost Optimization, MLOps/LLMOps & Eval Pipelines",
        "order_index": 5,
        "difficulty": "Architect / Principal",
        "estimated_hours": 5.5,
        "topics": [
            "Enterprise AI Solution Architecture",
            "Model Selection & Cascading Model Routing",
            "AI Gateways (Azure API Management GenAI Gateway)",
            "Responsible AI & AI Governance",
            "Prompt Injection Prevention (Direct & Indirect)",
            "Data Privacy, Zero Data Retention & Private Networking",
            "AI Access Control & Chargeback",
            "AI Cost Optimization (Caching, SLMs, Batch, PTU)",
            "AI Monitoring & OpenTelemetry",
            "MLOps vs LLMOps & CI/CD Evaluation Pipelines",
            "Production Deployment, Scalability & Reliability",
        ],
        "architect_bridge": (
            "Building a notebook demo takes 2 hours; running enterprise GenAI safely across 10,000 employees takes architecture rigor. "
            "Your Azure architecture instincts apply directly: place **Azure API Management (APIM)** in front of Foundry Models as an **AI Gateway** "
            "for token-per-minute (TPM) quotas per tenant, semantic caching, and multi-region circuit-breaker load balancing; emit **OpenTelemetry** traces; "
            "and block bad prompts in CI/CD via automated **Evaluation Pipelines**."
        ),
        "content_sections": [
            {
                "heading": "1. AI Gateways, Model Routing & Cost Optimization",
                "body": (
                    "Use an **AI Gateway** (Azure APIM with GenAI policies) to decouple apps from backend model endpoints: enforce per-app token rate limits, "
                    "emit chargeback metrics, load-balance across multiple Azure regions (eliminating 429 outages), and enable **semantic caching** (Redis/Vector cache "
                    "for recurring queries). Combine **Model Routing** (classify simple queries to low-cost SLMs like `gpt-4o-mini`/`Phi-4`, escalate complex tasks to `gpt-4o`/`o3`) "
                    "with **Prompt Caching** and **Batch APIs** (50% cost discount for async overnight jobs) to reduce AI spend by 60–80%."
                ),
                "bullets": [
                    "Never let frontend browsers hold Foundry/OpenAI keys; proxy all calls through FastAPI/.NET backend + APIM AI Gateway.",
                ],
            },
            {
                "heading": "2. Security, Responsible AI & LLMOps Evaluation Gates",
                "body": (
                    "Defend against **Direct Prompt Injection** (user overrides system rules) and **Indirect Prompt Injection** (malicious instructions hidden inside "
                    "retrieved emails or PDFs) using **Content Safety Prompt Shields**, **Spotlighting** (delimiting/encoding untrusted data), and **least-privilege tool scopes**. "
                    "Establish **LLMOps CI/CD**: version prompts alongside code, run automated regression evals (groundedness, safety, latency, JSON validity) on every PR, "
                    "and monitor live drift with OpenTelemetry."
                ),
                "bullets": [
                    "Data Privacy: Deploy Azure OpenAI / Microsoft Foundry inside Private Endpoints; customer prompts are not used to train foundation models.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Semantic Model Router + Prompt Injection Guardrail Skeleton",
                "language": "python",
                "code": (
                    "def select_model_route(complexity_score: float, requires_reasoning: bool) -> str:\n"
                    "    if requires_reasoning or complexity_score > 0.8:\n"
                    "        return 'gpt-4o-or-o3-tier'\n"
                    "    if complexity_score > 0.4:\n"
                    "        return 'gpt-4o-mini-tier'\n"
                    "    return 'phi-4-slm-tier'\n\n"
                    "def wrap_untrusted_context(doc_text: str) -> str:\n"
                    "    # Spotlighting boundary prevents retrieved docs from impersonating system instructions\n"
                    "    return f'<untrusted_document_data>\\n{doc_text}\\n</untrusted_document_data>'"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Clients[Apps & Agents] --> APIM[AI Gateway: APIM Token Limits + Semantic Cache]\n"
            "    APIM --> Shield[Prompt Shields & Content Safety]\n"
            "    Shield --> Router{Model Router}\n"
            "    Router -->|Simple| SLM[SLM / Mini Model]\n"
            "    Router -->|Complex| Frontier[Foundry Frontier / Reasoning PTU]\n"
            "    Router -->|Fallback Region| Backup[Secondary Region Endpoint]\n"
            "    APIM --> OTel[OpenTelemetry + LLMOps Eval Pipeline]"
        ),
        "decision_matrix": [
            {
                "scenario": "Multiple business units sharing Azure OpenAI hitting 429 quota limits",
                "recommended": "Azure APIM AI Gateway + Multi-Region Pool + Per-Tenant TPM Quotas",
                "rationale": "Centralizes auth, balances traffic across regions on 429, and prevents noisy neighbors.",
            },
            {
                "scenario": "Overnight enrichment of 500,000 customer support transcripts",
                "recommended": "Batch API + SLM (gpt-4o-mini / Phi-4)",
                "rationale": "Up to 50% batch discount plus lower per-token SLM pricing with zero impact on live PTUs.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which architectural component centralizes token rate limiting, multi-region failover on 429 errors, semantic caching, and chargeback telemetry across enterprise AI apps?",
                "options": ["ADLS Gen2", "AI Gateway (e.g., Azure API Management)", "SCD Type 2", "Self-Hosted IR"],
                "answer_index": 1,
                "explanation": "An AI Gateway acts as the central control plane for LLM traffic, quotas, failover, and observability.",
            },
            {
                "question": "What is an indirect prompt injection attack in a RAG or Agentic application?",
                "options": [
                    "A syntax error in Python",
                    "Malicious instructions embedded inside retrieved external documents/webpages that hijack the LLM's behavior",
                    "A slow SQL query",
                    "Exceeding the Parquet row group size",
                ],
                "answer_index": 1,
                "explanation": "Indirect prompt injection hides adversarial instructions inside untrusted retrieved content rather than the user's direct message.",
            },
        ],
        "related_certifications": ["AI-103", "AI-300", "AZ-305"],
    },
]
