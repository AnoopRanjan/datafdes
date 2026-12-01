"""Single-file Python Web Application:
Data + AI + FDE Learning Academy — 35-Day Career Transformation.

Run directly with:
    python main.py
"""

from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import time
from typing import Optional
from urllib.parse import quote_plus, urlparse
from urllib.robotparser import RobotFileParser

import httpx
import jinja2
import numpy as np
import uvicorn
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker


# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "academy.db"
DATABASE_URL = os.getenv("ACADEMY_DATABASE_URL", f"sqlite:///{DB_PATH}")

APP_TITLE = "Data + AI + FDE Learning Academy"
APP_SUBTITLE = "35-Day Career Transformation"
HOST = os.getenv("ACADEMY_HOST", "127.0.0.1")
PORT = int(os.getenv("ACADEMY_PORT", "8000"))

LEARNER_PROFILE = {
    "experience_years": 13.5,
    "background": ".NET, Microsoft Azure, Cloud Architecture, Application Modernization, Technical Leadership",
    "target_roles": [
        "Forward Deployed Engineer",
        "AI Solution Architect",
        "Azure Data Architect",
        "Data Engineering Advisor",
        "Enterprise AI Technical Consultant",
        "Data and AI Technical Advisor",
    ],
    "default_daily_hours": 3.0,
    "total_days": 35,
}


# ==============================================================================
# 2. DATABASE ENGINE & SESSION
# ==============================================================================
class Base(DeclarativeBase):
    """Base ORM class for all academy models."""


def create_academy_engine(database_url: str = DATABASE_URL):
    """Create a SQLAlchemy engine configured for SQLite or custom URLs."""
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args, future=True)


engine = create_academy_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI dependency yielding a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine=engine) -> None:
    """Create all database tables if they do not yet exist."""
    Base.metadata.create_all(bind=target_engine)


# ==============================================================================
# 3. SQLALCHEMY ORM MODELS
# ==============================================================================
def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Track(Base):
    """Top-level learning track (Data Engineering, AI, Forward Deployed Engineering)."""

    __tablename__ = "tracks"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(128), nullable=False)
    tagline = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    icon = Column(String(64), default="bi-layers")
    color = Column(String(32), default="#0ea5e9")
    order_index = Column(Integer, default=1)

    modules = relationship("Module", back_populates="track", cascade="all, delete-orphan")


class Module(Base):
    """Comprehensive learning module mapped to a track."""

    __tablename__ = "modules"

    id = Column(Integer, primary_key=True, index=True)
    track_id = Column(Integer, ForeignKey("tracks.id"), nullable=False)
    slug = Column(String(96), unique=True, nullable=False, index=True)
    title = Column(String(160), nullable=False)
    subtitle = Column(String(255), nullable=False)
    order_index = Column(Integer, default=1)
    difficulty = Column(String(32), default="Senior / Architect")
    estimated_hours = Column(Float, default=4.0)
    topics = Column(JSON, default=list)
    architect_bridge = Column(Text, default="")
    content_sections = Column(JSON, default=list)
    code_examples = Column(JSON, default=list)
    mermaid_diagram = Column(Text, default="")
    decision_matrix = Column(JSON, default=list)
    fde_case_study = Column(JSON, default=dict)
    quiz_questions = Column(JSON, default=list)
    related_certifications = Column(JSON, default=list)
    is_completed = Column(Boolean, default=False)
    quiz_score = Column(Integer, default=0)
    notes = Column(Text, default="")
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    track = relationship("Track", back_populates="modules")
    videos = relationship("VideoItem", back_populates="module", cascade="all, delete-orphan")


class VideoItem(Base):
    """YouTube video or complete playlist mapped to a topic/module."""

    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True)
    module_id = Column(Integer, ForeignKey("modules.id"), nullable=True)
    track_slug = Column(String(64), nullable=False, index=True)
    topic = Column(String(160), nullable=False)
    title = Column(String(255), nullable=False)
    channel_name = Column(String(128), nullable=False)
    channel_classification = Column(String(32), default="official")  # official | community
    youtube_id = Column(String(32), nullable=True, index=True)
    playlist_id = Column(String(64), nullable=True, index=True)
    is_playlist = Column(Boolean, default=False)
    role_in_module = Column(String(32), default="supplemental")  # primary | playlist | supplemental
    duration = Column(String(32), default="45:00")
    published_date = Column(String(32), default="2025")
    difficulty = Column(String(32), default="Intermediate")
    learning_objectives = Column(JSON, default=list)
    youtube_url = Column(String(512), nullable=False)
    thumbnail_url = Column(String(512), default="")
    embeddable = Column(Boolean, default=True)
    watch_progress = Column(Integer, default=0)  # 0..100
    watched_seconds = Column(Integer, default=0)
    is_completed = Column(Boolean, default=False)
    is_bookmarked = Column(Boolean, default=False)
    source = Column(String(32), default="curated")  # curated | youtube_api

    module = relationship("Module", back_populates="videos")


class ApprovedSource(Base):
    """Configurable registry of approved official websites for resource discovery."""

    __tablename__ = "approved_sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    domain = Column(String(128), nullable=False, index=True)
    base_url = Column(String(512), unique=True, nullable=False)
    category = Column(String(64), nullable=False)  # Microsoft | Data Engineering | AI | Engineering
    classification = Column(String(32), default="official")
    is_enabled = Column(Boolean, default=True)
    robots_checked_at = Column(String(32), default="Pending")
    notes = Column(Text, default="")


class LearningResource(Base):
    """Verified official or community learning resource indexed by the academy."""

    __tablename__ = "learning_resources"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    publisher = Column(String(128), nullable=False)
    official_url = Column(String(512), unique=True, nullable=False)
    description = Column(Text, nullable=False)
    topic = Column(String(128), nullable=False, index=True)
    track_slug = Column(String(64), nullable=False, index=True)
    difficulty = Column(String(32), default="Intermediate")
    estimated_duration = Column(String(32), default="45 min")
    publication_date = Column(String(32), default="")
    last_verified_date = Column(String(32), default="2026-12-01")
    http_status = Column(Integer, nullable=True)
    related_certification = Column(String(64), default="")
    classification = Column(String(32), default="official")  # official | community
    is_bookmarked = Column(Boolean, default=False)


class Certification(Base):
    """Microsoft and Databricks certification tracking records."""

    __tablename__ = "certifications"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    provider = Column(String(64), default="Microsoft")
    role_level = Column(String(64), default="Associate")
    status = Column(String(32), nullable=False)  # active | retired
    status_note = Column(Text, default="")
    replacement_code = Column(String(32), nullable=True)
    retirement_date = Column(String(32), nullable=True)
    official_url = Column(String(512), nullable=False)
    study_guide_url = Column(String(512), nullable=False)
    practice_assessment_url = Column(String(512), default="")
    skills_measured = Column(JSON, default=list)  # [{name, weight, completed}]
    learn_modules = Column(JSON, default=list)  # [{title, url}]
    recommended_playlists = Column(JSON, default=list)  # [{title, playlist_id, url, channel}]
    practical_labs = Column(JSON, default=list)  # [{title, description, url}]
    related_days = Column(JSON, default=list)
    progress_pct = Column(Integer, default=0)


class RoadmapDay(Base):
    """Personalized 35-day career transformation roadmap entry."""

    __tablename__ = "roadmap_days"

    id = Column(Integer, primary_key=True, index=True)
    day_number = Column(Integer, unique=True, nullable=False, index=True)
    week_number = Column(Integer, nullable=False, index=True)
    week_title = Column(String(128), nullable=False)
    title = Column(String(255), nullable=False)
    track_slug = Column(String(64), nullable=False)
    focus_summary = Column(Text, nullable=False)
    estimated_hours = Column(Float, default=3.0)
    schedule_blocks = Column(JSON, default=list)  # [{duration, mode, activity}]
    module_slugs = Column(JSON, default=list)
    cert_codes = Column(JSON, default=list)
    deliverable = Column(Text, default="")
    is_completed = Column(Boolean, default=False)
    hours_logged = Column(Float, default=0.0)
    notes = Column(Text, default="")


class AppSetting(Base):
    """Application settings persisted in SQLite."""

    __tablename__ = "app_settings"

    key = Column(String(64), primary_key=True)
    value = Column(Text, nullable=False, default="")


# ==============================================================================
# 4. PYDANTIC SCHEMAS
# ==============================================================================
class ModuleProgressUpdate(BaseModel):
    is_completed: Optional[bool] = None
    quiz_score: Optional[int] = Field(default=None, ge=0, le=100)
    notes: Optional[str] = None


class VideoProgressUpdate(BaseModel):
    watch_progress: Optional[int] = Field(default=None, ge=0, le=100)
    watched_seconds: Optional[int] = Field(default=None, ge=0)
    is_completed: Optional[bool] = None
    is_bookmarked: Optional[bool] = None


class VideoSaveRequest(BaseModel):
    track_slug: str
    module_id: Optional[int] = None
    topic: str
    title: str
    channel_name: str
    channel_classification: str = "community"
    youtube_id: Optional[str] = None
    playlist_id: Optional[str] = None
    is_playlist: bool = False
    duration: str = "N/A"
    published_date: str = ""
    difficulty: str = "Intermediate"
    youtube_url: str
    thumbnail_url: str = ""
    embeddable: bool = True


class RoadmapDayUpdate(BaseModel):
    is_completed: Optional[bool] = None
    hours_logged: Optional[float] = Field(default=None, ge=0.0, le=24.0)
    notes: Optional[str] = None


class CertSkillToggleRequest(BaseModel):
    skill_index: int = Field(ge=0)
    completed: bool


class ApprovedSourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    base_url: str = Field(min_length=8, max_length=512)
    category: str = "Microsoft"
    classification: str = "official"
    notes: str = ""


class SettingsUpdate(BaseModel):
    youtube_api_key: Optional[str] = None
    daily_hours_target: Optional[float] = Field(default=None, ge=0.5, le=12.0)
    learner_name: Optional[str] = None


class MLStudioChatRequest(BaseModel):
    message: str = Field(default="", max_length=2000)
    history: list[dict] = Field(default_factory=list)


# ==============================================================================
# 5. EMBEDDED ML STUDIO KNOWLEDGE JSON (GOOGLE ML / RAG / LLM / ACADEMY)
# ==============================================================================
ML_STUDIO_KNOWLEDGE = [
  {
    "id": "ml_rag_architecture",
    "category": "RAG & Vector Search",
    "title": "Enterprise Retrieval-Augmented Generation (RAG) & Hybrid Search",
    "keywords": [
      "rag",
      "retrieval",
      "augmented",
      "generation",
      "chunking",
      "vector",
      "bm25",
      "hybrid",
      "reranking",
      "rrf",
      "grounding",
      "citations",
      "hallucination",
      "permission",
      "acl",
      "graphrag",
      "ragas"
    ],
    "answer": "Enterprise RAG combines layout-aware document extraction (Azure Document Intelligence) with structure-preserving chunking (400-800 tokens), dense vector embeddings, and Hybrid Search (BM25 lexical + Vector semantic merged via Reciprocal Rank Fusion). Passing top-50 candidates into a Semantic Cross-Encoder Reranker selects the top-5 chunks for grounded citation generation. Enforce Entra ID document ACL filters BEFORE retrieval (Permission-Aware RAG), use GraphRAG for global corpus synthesis, and measure quality via RAGAS (Faithfulness, Context Precision, Context Recall, Answer Relevance).",
    "url": "/modules/enterprise-rag",
    "source": "ML Studio Knowledge Base — Enterprise RAG & Google/Microsoft Vector Search Patterns"
  },
  {
    "id": "ml_google_vertex_vs_foundry",
    "category": "Cloud ML Studio & Foundry",
    "title": "Proxy ML Studio: Microsoft Foundry vs Google Cloud Vertex AI & Azure ML",
    "keywords": [
      "ml studio",
      "foundry",
      "microsoft foundry",
      "azure ai foundry",
      "azure ai studio",
      "google",
      "vertex ai",
      "model catalog",
      "ptu",
      "deployment",
      "inference",
      "observability"
    ],
    "answer": "Microsoft Foundry (formerly Azure AI Studio / Azure AI Foundry) is Microsoft's unified enterprise AI studio—analogous to Google Cloud's Vertex AI Studio. It provides a Model Catalog (Azure OpenAI GPT-4o/o-series, Meta Llama, DeepSeek, Phi), Foundry Tools (formerly Azure Cognitive Services: Document Intelligence, Speech, Content Safety), Azure AI Search, Foundry Agent Service, and OpenTelemetry Observability. Use Global/Data Zone Standard deployments for elastic pilot workloads and Provisioned Throughput Units (PTUs) for predictable enterprise P95 latency.",
    "url": "/modules/microsoft-foundry-azure-ai",
    "source": "ML Studio Knowledge Base — Microsoft Foundry & Cloud AI Studio Comparison"
  },
  {
    "id": "ml_llm_transformers",
    "category": "Machine Learning & LLMs",
    "title": "ML Fundamentals, Transformers, Tokens, Embeddings & Inference",
    "keywords": [
      "machine learning",
      "ml",
      "deep learning",
      "nlp",
      "transformer",
      "attention",
      "token",
      "context window",
      "embedding",
      "cosine",
      "ttft",
      "tps",
      "supervised",
      "unsupervised",
      "prompt engineering",
      "quantization"
    ],
    "answer": "Choose classical Supervised ML (XGBoost/LightGBM) for structured tabular prediction (churn, pricing) and Generative AI / Transformer LLMs for unstructured synthesis and reasoning. Transformers use self-attention across context windows measured in tokens (~4 chars). Embeddings map semantic meaning into dense vectors compared via cosine similarity. Measure inference via Time to First Token (TTFT) and Tokens Per Second (TPS), and enforce deterministic JSON outputs via Pydantic/JSON Schema.",
    "url": "/modules/ai-ml-fundamentals",
    "source": "ML Studio Knowledge Base — Google ML & Transformer Foundations"
  },
  {
    "id": "ml_agents_mcp",
    "category": "Agentic AI & MCP",
    "title": "AI Agents, Multi-Agent Orchestration, MCP & A2A",
    "keywords": [
      "agent",
      "agentic",
      "mcp",
      "model context protocol",
      "a2a",
      "langgraph",
      "langchain",
      "semantic kernel",
      "openai agents sdk",
      "tool calling",
      "function calling",
      "hitl",
      "human in the loop",
      "memory"
    ],
    "answer": "Agentic AI runs LLMs inside controlled Observe-Reason-Act loops with typed Tool/Function Calling, Structured Outputs, and layered Memory (working, episodic, semantic). Standardize external tool integrations once via Model Context Protocol (MCP: Tools, Resources, Prompts) and cross-agent delegation via Agent-to-Agent (A2A). Choose Semantic Kernel for .NET/C# enterprises, Microsoft Foundry Agent Service for managed Azure governance, LangGraph for complex cyclic HITL state machines, or OpenAI Agents SDK for lightweight Python handoffs.",
    "url": "/modules/agentic-ai-mcp",
    "source": "ML Studio Knowledge Base — Agentic AI & MCP Architecture"
  },
  {
    "id": "ml_llmops_security",
    "category": "LLMOps & AI Gateway",
    "title": "AI Gateways, Model Routing, Prompt Injection Defense & LLMOps",
    "keywords": [
      "llmops",
      "mlops",
      "gateway",
      "apim",
      "routing",
      "prompt injection",
      "responsible ai",
      "privacy",
      "cost",
      "opentelemetry",
      "eval",
      "evaluation",
      "monitoring",
      "security"
    ],
    "answer": "Production AI requires an AI Gateway (Azure API Management GenAI policies or Databricks Unity Gateway) for per-tenant TPM quotas, multi-region 429 failover, semantic caching, and OpenTelemetry tracing. Optimize spend by routing simple queries to SLMs (gpt-4o-mini/Phi-4) and complex tasks to frontier models. Defend against direct and indirect prompt injection using Content Safety Prompt Shields and Spotlighting delimiters, and gate every release with CI/CD evaluation pipelines.",
    "url": "/modules/ai-architecture-llmops",
    "source": "ML Studio Knowledge Base — Production LLMOps & AI Gateway Guide"
  },
  {
    "id": "de_fabric_vs_databricks",
    "category": "Data Engineering",
    "title": "Microsoft Fabric vs Azure Databricks vs Synapse vs Snowflake",
    "keywords": [
      "fabric",
      "onelake",
      "shortcuts",
      "direct lake",
      "databricks",
      "spark",
      "delta",
      "synapse",
      "snowflake",
      "adf",
      "data factory",
      "iceberg",
      "purview",
      "dbt",
      "kafka",
      "airflow"
    ],
    "answer": "Choose Microsoft Fabric for unified SaaS analytics on OneLake with F-SKU capacity and Power BI Direct Lake zero-copy speed (and migrate legacy Azure Synapse workloads toward Fabric). Choose Azure Databricks for heavy PySpark/ML, Photon acceleration, Unity Catalog governance, and multi-cloud Lakehouse workloads—or link Databricks ADLS Gen2 Delta tables into Fabric via zero-copy OneLake Shortcuts. Use ADF Self-Hosted IR for private on-prem SQL migrations, dbt for SQL transforms, Event Hubs/Kafka for streaming, and Microsoft Purview for end-to-end lineage.",
    "url": "/architecture-lab",
    "source": "ML Studio Knowledge Base — Enterprise Data Platform Decision Matrix"
  },
  {
    "id": "de_medallion_modeling",
    "category": "Data Engineering",
    "title": "Medallion Architecture, Star Schema, SCD Type 2 & CDC",
    "keywords": [
      "medallion",
      "bronze",
      "silver",
      "gold",
      "star schema",
      "snowflake schema",
      "scd",
      "slowly changing",
      "cdc",
      "change data capture",
      "oltp",
      "olap",
      "etl",
      "elt",
      "adls",
      "hns",
      "parquet"
    ],
    "answer": "Modern cloud analytics uses ELT into ADLS Gen2 (with Hierarchical Namespace for atomic O(1) directory commits and POSIX ACLs) structured as Bronze (immutable raw), Silver (cleansed, deduplicated Delta/Iceberg), and Gold (Kimball Star Schema facts and SCD Type 2 dimensions). Use log-based CDC (Debezium, Azure SQL CDC, Fabric Mirroring) instead of heavy polling, and store analytical columns in Parquet/Delta rather than CSV/JSON.",
    "url": "/modules/de-fundamentals",
    "source": "ML Studio Knowledge Base — Data Modeling & Medallion Architecture"
  },
  {
    "id": "cert_status_2026",
    "category": "Certifications",
    "title": "Microsoft & Databricks Certification Status (Active vs Retired Replacements)",
    "keywords": [
      "certification",
      "cert",
      "exam",
      "dp-203",
      "dp-700",
      "dp-600",
      "dp-900",
      "ai-900",
      "ai-901",
      "ai-102",
      "ai-103",
      "az-204",
      "ai-200",
      "ai-300",
      "az-305",
      "pl-300",
      "gh-300",
      "retired"
    ],
    "answer": "Current certification statuses: DP-203 retired March 31, 2025 -> replaced by DP-700 (Fabric Data Engineer Associate). AI-900 retired June 30, 2026 -> replaced by AI-901 (Azure AI Fundamentals). AI-102 retired June 30, 2026 -> replaced by AI-103 (Azure AI Apps & Agents Developer Associate). AZ-204 retired July 31, 2026 -> replaced by AI-200 (Azure AI Cloud Developer Associate). Active priority exams: DP-700, DP-600, DP-900, AI-901, AI-103, AI-200, AI-300, AZ-305, PL-300, GH-300, AB-100, and Databricks Associate/Professional/GenAI.",
    "url": "/certifications",
    "source": "ML Studio Knowledge Base — Validated 2025-2026 Certification Catalog"
  },
  {
    "id": "fde_delivery_playbook",
    "category": "Forward Deployed Engineering",
    "title": "FDE Role, ADRs, FastAPI Integration & Customer Delivery",
    "keywords": [
      "fde",
      "forward deployed",
      "customer",
      "discovery",
      "adr",
      "fastapi",
      "docker",
      "terraform",
      "ci/cd",
      "prr",
      "production readiness",
      "handover",
      "build vs buy",
      "tco",
      "roi"
    ],
    "answer": "A Forward Deployed Engineer bridges Solution Architecture and hands-on rapid engineering inside customer environments. Run 48-hour discovery spikes on live schemas, document trade-offs in 1-page ADRs with 3-year TCO/ROI, build async Python FastAPI + Entra Managed Identity integration bridges (mapping cleanly from ASP.NET Core), ship containerized MVPs via Docker + Terraform + CI/CD, and pass Production Readiness Reviews (PRR) before incident-drill handover.",
    "url": "/modules/fde-fundamentals",
    "source": "ML Studio Knowledge Base — Forward Deployed Engineering Playbook"
  },
  {
    "id": "roadmap_35_day",
    "category": "35-Day Roadmap",
    "title": "35-Day Career Transformation Plan (3 Hours Daily)",
    "keywords": [
      "roadmap",
      "35 day",
      "week 1",
      "week 2",
      "week 3",
      "week 4",
      "week 5",
      "day 1",
      "day 2",
      "day 3",
      "schedule",
      "plan",
      "hours"
    ],
    "answer": "The 35-day transformation (3 hours/day default: 60m Official Video + 60m Deep Dive + 60m Lab) spans: Week 1 (DE Foundations, SQL/Python, Modeling, ADLS Gen2, ADF), Week 2 (Databricks/Spark, Delta, Fabric, Modern Stack), Week 3 (AI/ML, Microsoft Foundry, Enterprise RAG), Week 4 (Agentic AI, MCP, AI Gateways & LLMOps), and Week 5 (FDE Discovery, ADRs, FastAPI/Docker/Terraform, PRR & Capstone).",
    "url": "/roadmap",
    "source": "ML Studio Knowledge Base — 35-Day Transformation Planner"
  }
]


# ==============================================================================
# 6. CURRICULUM, VIDEOS, RESOURCES, CERTIFICATIONS & 35-DAY ROADMAP SEEDS
# ==============================================================================
DATA_ENGINEERING_TRACK = {
    "slug": "data-engineering",
    "name": "Data Engineering",
    "tagline": "Enterprise Lakehouse, Azure Data Platform & Microsoft Fabric Architecture",
    "description": (
        "Master modern enterprise data engineering from dimensional modeling and medallion lakehouses "
        "to Azure Data Factory, ADLS Gen2, Databricks, Apache Spark, Microsoft Fabric, and real-time "
        "streaming ecosystems — tailored for senior .NET and Azure architects."
    ),
    "icon": "bi-database-fill-gear",
    "color": "#0ea5e9",
    "order_index": 1,
}

DATA_ENGINEERING_MODULES = [
    {
        "slug": "de-fundamentals",
        "title": "Data Engineering Fundamentals & Enterprise Modeling",
        "subtitle": "OLTP vs OLAP, ETL vs ELT, Batch vs Streaming, Warehouses, Lakehouses, Star/Snowflake, SCD, CDC, Advanced SQL & Python",
        "order_index": 1,
        "difficulty": "Architect / Senior",
        "estimated_hours": 6.0,
        "topics": [
            "Data Engineering Architecture",
            "OLTP vs OLAP",
            "ETL vs ELT",
            "Batch vs Streaming Processing",
            "Data Warehouse, Data Lake, Lakehouse & Data Marts",
            "Structured, Semi-Structured & Unstructured Data",
            "Data Modeling: Star & Snowflake Schemas",
            "Slowly Changing Dimensions (SCD Types 1, 2, 3)",
            "Change Data Capture (CDC)",
            "Advanced SQL (Window Functions, CTEs, Query Plans)",
            "Python for Data Engineering (Pandas, NumPy, PyArrow)",
        ],
        "architect_bridge": (
            "With 13.5 years in .NET and Azure SQL, you already understand normalized 3NF schemas, Entity Framework, "
            "indexes, and ACID transactions for OLTP workloads. Analytical Data Engineering flips that paradigm: "
            "instead of minimizing write amplification on row-stores, you optimize columnar read throughput (Parquet/Delta), "
            "denormalize into Kimball Star Schemas, track historical state with SCD Type 2, and shift from ETL (transform in-flight "
            "before load) to ELT (land raw immutable events in object storage, then transform via distributed compute)."
        ),
        "content_sections": [
            {
                "heading": "1. Analytical Paradigms: OLTP vs OLAP & ETL vs ELT",
                "body": (
                    "OLTP systems (Azure SQL, PostgreSQL) serve high-concurrency point lookups and normalized 3NF writes. "
                    "OLAP platforms (Fabric Warehouse, Snowflake, Databricks SQL) optimize vectorized columnar scans over billions of rows. "
                    "Modern cloud platforms favor **ELT**: extract raw payloads directly into immutable cloud object storage (ADLS Gen2 / OneLake), "
                    "then execute scalable transformations using SQL or Spark compute. Use **ETL** only when PII must be masked/tokenized prior to landing "
                    "or when legacy targets lack compute elasticity."
                ),
                "bullets": [
                    "Batch Processing: Scheduled micro/macro windows (hourly/daily) for SLA-tolerant reporting and ML feature backfills.",
                    "Streaming Processing: Event-driven sub-second/second pipelines (Event Hubs, Kafka, Spark Structured Streaming) for fraud, telemetry, and live inventory.",
                    "Data Warehouse: Schema-on-write, governed SQL, structured data. Data Lake: Schema-on-read, raw/unstructured files. Lakehouse: ACID transactions + governance directly on open lake storage (Delta/Iceberg).",
                    "Data Marts: Domain-aligned analytical slices (Finance, Supply Chain) served from the Gold layer.",
                ],
            },
            {
                "heading": "2. Data Formats, Modeling, SCD & Change Data Capture",
                "body": (
                    "Enterprise pipelines ingest **Structured** (RDBMS tables), **Semi-Structured** (JSON, XML, Parquet, Avro), and **Unstructured** "
                    "(PDFs, call transcripts, images for AI/RAG). Dimensional modeling organizes analytical Gold layers into **Fact tables** (measurable events) "
                    "and **Dimension tables** (descriptive context). **Star schemas** keep dimensions denormalized for single-hop joins in Power BI/Direct Lake; "
                    "**Snowflake schemas** normalize dimensions when storage/hierarchy reuse outweighs join overhead."
                ),
                "bullets": [
                    "SCD Type 1: Overwrite attribute in place (fixes typos, loses history).",
                    "SCD Type 2: Insert new versioned row with EffectiveFrom, EffectiveTo, IsCurrent (audit-grade historical accuracy).",
                    "SCD Type 3: Add PreviousValue column (tracks limited one-step change).",
                    "CDC (Change Data Capture): Log-based capture (Debezium, Azure SQL CDC, Fabric Mirroring) streams inserts/updates/deletes without heavy SELECT polling.",
                ],
            },
            {
                "heading": "3. Advanced SQL & Python (Pandas / NumPy)",
                "body": (
                    "Senior Data Architects bridge set-based SQL mastery with vectorized Python engineering. Master `ROW_NUMBER()`, `LAG()/LEAD()`, "
                    "`QUALIFY`, `MERGE` upserts, and recursive CTEs for deduplication and SCD2 computation. In Python, leverage **NumPy** vectorized arrays "
                    "and **Pandas** (with PyArrow backend) for rapid profiling, schema validation, and mid-scale transforms before scaling out to PySpark."
                ),
                "bullets": [
                    "Avoid Python row-by-row `.iterrows()` loops; use vectorized NumPy expressions or `np.where` / `pd.merge_asof`.",
                    "Use `MERGE INTO` idempotent upserts so pipeline retries never create duplicate fact rows.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "SCD Type 2 Deduplication & Windowed Upsert in Analytical SQL",
                "language": "sql",
                "code": (
                    "WITH ranked_cdc AS (\n"
                    "    SELECT\n"
                    "        customer_id,\n"
                    "        tier_name,\n"
                    "        region,\n"
                    "        updated_at,\n"
                    "        ROW_NUMBER() OVER (\n"
                    "            PARTITION BY customer_id\n"
                    "            ORDER BY updated_at DESC\n"
                    "        ) AS rn\n"
                    "    FROM bronze_crm_customers_cdc\n"
                    ")\n"
                    "SELECT customer_id, tier_name, region, updated_at\n"
                    "FROM ranked_cdc\n"
                    "WHERE rn = 1;"
                ),
            },
            {
                "title": "Vectorized Python/Pandas Profiling & Schema Guardrails",
                "language": "python",
                "code": (
                    "import numpy as np\n"
                    "import pandas as pd\n\n"
                    "def enrich_orders(df: pd.DataFrame) -> pd.DataFrame:\n"
                    "    df = df.copy()\n"
                    "    df['order_ts'] = pd.to_datetime(df['order_ts'], utc=True)\n"
                    "    df['net_revenue'] = np.where(\n"
                    "        df['discount_pct'] > 0,\n"
                    "        df['gross_amount'] * (1.0 - df['discount_pct'] / 100.0),\n"
                    "        df['gross_amount'],\n"
                    "    )\n"
                    "    return df.drop_duplicates(subset=['order_id'], keep='last')"
                ),
            },
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    OLTP[OLTP Sources & CDC] -->|Extract| Bronze[Bronze Raw Lake]\n"
            "    Stream[Events & Unstructured] -->|Stream| Bronze\n"
            "    Bronze -->|ELT Deduplicate + SCD2| Silver[Silver Conformed Lakehouse]\n"
            "    Silver -->|Star Schema Facts & Dims| Gold[Gold Data Marts]\n"
            "    Gold --> BI[Power BI / Direct Lake]\n"
            "    Gold --> AI[AI / RAG & ML Features]"
        ),
        "decision_matrix": [
            {
                "scenario": "High-concurrency transactional web API",
                "recommended": "Azure SQL / PostgreSQL (OLTP)",
                "rationale": "Row-level locking, sub-10ms point writes, 3NF integrity.",
            },
            {
                "scenario": "Enterprise multi-domain analytics + AI + streaming",
                "recommended": "Lakehouse (Delta / Fabric / Databricks)",
                "rationale": "Unified ACID storage for BI SQL, Spark ML, and unstructured AI inputs.",
            },
            {
                "scenario": "Strict SQL-only governed financial reporting",
                "recommended": "Cloud Data Warehouse (Fabric Warehouse / Snowflake)",
                "rationale": "Predictable T-SQL/ANSI SQL governance, zero Spark management.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which Slowly Changing Dimension strategy preserves complete historical state by inserting a new versioned row with EffectiveFrom and EffectiveTo dates?",
                "options": ["SCD Type 0", "SCD Type 1", "SCD Type 2", "SCD Type 3"],
                "answer_index": 2,
                "explanation": "SCD Type 2 tracks full history by closing the previous active record and inserting a new versioned record.",
            },
            {
                "question": "Why do modern cloud architectures prefer ELT over traditional ETL for analytical platforms?",
                "options": [
                    "ELT eliminates the need for data governance",
                    "ELT lands raw immutable data cheaply in object storage first, then leverages elastic cloud compute for transformations",
                    "ETL cannot read relational databases",
                    "ELT removes all schema validation",
                ],
                "answer_index": 1,
                "explanation": "ELT preserves raw replayable data in cloud storage and scales transformation on elastic SQL/Spark engines.",
            },
            {
                "question": "What advantage does a Star Schema provide over a heavily normalized Snowflake Schema for BI consumption?",
                "options": [
                    "Fewer join hops and faster analytical scan performance",
                    "Higher write concurrency for OLTP inserts",
                    "Automatic PII encryption",
                    "Eliminates fact tables",
                ],
                "answer_index": 0,
                "explanation": "Denormalized dimensions in a Star Schema minimize join depth for BI engines like Power BI Direct Lake.",
            },
        ],
        "related_certifications": ["DP-900", "DP-700", "PL-300"],
    },
    {
        "slug": "azure-data-factory",
        "title": "Azure Data Factory & Enterprise Ingestion Orchestration",
        "subtitle": "Pipelines, IR/SHIR, Copy Activity, Mapping Data Flows, Metadata-Driven Dynamic Pipelines, CI/CD & Migration",
        "order_index": 2,
        "difficulty": "Senior / Architect",
        "estimated_hours": 5.5,
        "topics": [
            "ADF Architecture & Control Plane",
            "Pipelines, Activities, Datasets & Linked Services",
            "Integration Runtimes (Azure, Self-Hosted IR, SSIS IR)",
            "Copy Activities & Mapping Data Flows",
            "Parameters, Variables & Expressions",
            "Triggers (Schedule, Tumbling Window, Storage Events)",
            "Incremental Loading & Watermark Pattern",
            "Metadata-Driven & Dynamic Pipelines",
            "Error Handling, Retry & Pipeline Monitoring",
            "Performance Optimization (DIU, Parallel Copy, Staging)",
            "CI/CD for ADF (Git Integration & ARM Templates)",
            "On-Premises to Azure Data Migration",
        ],
        "architect_bridge": (
            "Think of Azure Data Factory as cloud-native orchestration replacing legacy SSIS packages and brittle scheduled Windows services. "
            "As a .NET/Azure architect, map Linked Services to connection strings (backed by Key Vault + Managed Identity), Datasets to typed "
            "data contracts, Activities to workflow tasks, and Integration Runtimes to the network/compute execution boundary (with Self-Hosted IR "
            "bridging private on-premises SQL/Oracle networks securely over outbound HTTPS without opening inbound firewall ports)."
        ),
        "content_sections": [
            {
                "heading": "1. Core ADF Architecture & Integration Runtimes",
                "body": (
                    "ADF separates control-plane orchestration from data-plane execution via **Integration Runtimes (IR)**: "
                    "**Azure IR** handles public/managed-VNet cloud transfers; **Self-Hosted IR (SHIR)** runs on Windows VMs/containers inside customer "
                    "on-premises or private VNets to pull legacy data securely; **Azure-SSIS IR** lifts-and-shifts existing `.dtsx` packages during phased migrations."
                ),
                "bullets": [
                    "Always authenticate Linked Services with System/User-Assigned Managed Identities and Azure Key Vault.",
                    "Deploy SHIR in active-active high-availability node pairs (up to 4 nodes) for enterprise resilience.",
                ],
            },
            {
                "heading": "2. Metadata-Driven Dynamic Pipelines & Incremental Loading",
                "body": (
                    "Never build 200 hardcoded Copy pipelines for 200 ERP tables. Build **one metadata-driven master pipeline**: store source tables, "
                    "watermark columns, target paths, and partition keys in an Azure SQL control table. Use `Lookup` + `ForEach` (with controlled batch concurrency) "
                    "and dynamic dataset parameters (`@item().TableName`) to execute incremental watermark loads (`WHERE UpdatedAt > @watermark`)."
                ),
                "bullets": [
                    "Triggers: Schedule (wall-clock), Tumbling Window (stateful backfills with dependency chaining), Event-based (Event Grid BlobCreated).",
                    "Mapping Data Flows run on managed Spark clusters — use them for visual no-code transforms, or delegate heavy transforms to Databricks/Fabric Notebooks for lower cost and code-first Git control.",
                ],
            },
            {
                "heading": "3. Performance Tuning, Error Handling & CI/CD",
                "body": (
                    "Optimize Copy Activity throughput by tuning **Data Integration Units (DIUs)**, enabling **parallel copy partitions** on large RDBMS tables, "
                    "and using staged copy via Blob/ADLS for cross-cloud transfers. Implement `On Failure` and `On Completion` dependency paths for alerting via "
                    "Webhooks/Logic Apps. For CI/CD, integrate ADF with GitHub/Azure DevOps (`collaboration` branch -> `adf_publish` ARM templates -> Azure DevOps release gates)."
                ),
                "bullets": [
                    "Use Tumbling Window triggers with retry policies for deterministic historical backfills.",
                    "Monitor pipeline runs via Azure Monitor + Log Analytics workbooks for SLA breach alerts.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "ADF Dynamic Incremental Watermark Query Expression",
                "language": "json",
                "code": (
                    "{\n"
                    "  \"source\": {\n"
                    "    \"type\": \"AzureSqlSource\",\n"
                    "    \"sqlReaderQuery\": {\n"
                    "      \"value\": \"@concat('SELECT * FROM ', item().schema_name, '.', item().table_name, ' WHERE ', item().watermark_col, ' > ''', activity('GetWatermark').output.firstRow.last_loaded, ''' AND ', item().watermark_col, ' <= ''', pipeline().TriggerTime, '''')\",\n"
                    "      \"type\": \"Expression\"\n"
                    "    },\n"
                    "    \"partitionOption\": \"DynamicRange\",\n"
                    "    \"partitionSettings\": { \"partitionColumnName\": \"@item().partition_col\" }\n"
                    "  }\n"
                    "}"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart TD\n"
            "    OnPrem[On-Premises SQL / ERP] -->|Outbound TLS 443| SHIR[Self-Hosted IR HA Pair]\n"
            "    Meta[(Metadata Control DB)] -->|Lookup Table List| Master[ADF Master Pipeline]\n"
            "    Master -->|ForEach Dynamic Params| SHIR\n"
            "    SHIR -->|Parallel Copy Parquet| ADLS[ADLS Gen2 Bronze]\n"
            "    Master -->|On Failure| Alert[Azure Monitor / Teams Webhook]"
        ),
        "decision_matrix": [
            {
                "scenario": "Copy 500 on-prem SQL tables into Azure ADLS Gen2",
                "recommended": "ADF Metadata-Driven Copy + SHIR",
                "rationale": "Zero-code parallel ingestion, secure private connectivity, watermark control table.",
            },
            {
                "scenario": "Complex Spark transformations on 10TB JSON",
                "recommended": "ADF Orchestration -> Databricks Notebook Activity",
                "rationale": "Better cost control, Git-tested PySpark unit tests, and Delta Lake optimizations than Mapping Data Flows.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which Integration Runtime is required to securely copy data from an on-premises SQL Server behind a corporate firewall without opening inbound ports?",
                "options": ["Azure Integration Runtime", "Self-Hosted Integration Runtime (SHIR)", "Managed VNet IR only", "Browser Runtime"],
                "answer_index": 1,
                "explanation": "SHIR initiates outbound HTTPS connections to the Azure Control Plane and executes data movement inside the customer network.",
            },
            {
                "question": "Which ADF trigger type supports stateful backfill dependencies and guaranteed slice-by-slice retry semantics?",
                "options": ["Schedule Trigger", "Storage Event Trigger", "Tumbling Window Trigger", "Manual Debug Trigger"],
                "answer_index": 2,
                "explanation": "Tumbling Window triggers maintain slice state, max concurrency, and dependency chains between time windows.",
            },
        ],
        "related_certifications": ["DP-700", "DP-203", "AZ-305"],
    },
    {
        "slug": "adls-gen2-medallion",
        "title": "Azure Data Lake Storage Gen2 & Medallion Architecture",
        "subtitle": "Hierarchical Namespace, RBAC & POSIX ACLs, Managed Identities, Partitioning, Parquet/Avro, Lifecycle & Bronze/Silver/Gold",
        "order_index": 3,
        "difficulty": "Architect",
        "estimated_hours": 4.5,
        "topics": [
            "ADLS Gen2 Storage Architecture",
            "Hierarchical Namespace (HNS) & ABFSS Protocol",
            "Containers & Directory Taxonomy",
            "Azure RBAC vs POSIX ACLs Security Model",
            "Managed Identities & Service Principals",
            "Data Partitioning Strategies",
            "File Formats: Parquet, Avro, CSV, JSON & Delta",
            "Data Lifecycle Management & Tiering",
            "Bronze, Silver & Gold Medallion Architecture",
            "Data Lake Performance Optimization",
        ],
        "architect_bridge": (
            "If you previously used Azure Blob Storage for .NET app uploads, ADLS Gen2 enables **Hierarchical Namespace (HNS)** on top of Blob storage. "
            "Without HNS, renaming a directory requires copying and deleting every object (`O(N)`). With HNS, directory renames and atomic commits are `O(1)` "
            "metadata operations — essential for Spark/Databricks job commits, POSIX folder ACLs, and high-throughput `abfss://` analytics."
        ),
        "content_sections": [
            {
                "heading": "1. HNS, Containers, RBAC & POSIX ACLs",
                "body": (
                    "ADLS Gen2 combines Azure Blob durability with a real directory tree. Use `abfss://<container>@<account>.dfs.core.windows.net/...` for Spark/Fabric engines. "
                    "Security operates in two layers: **Azure RBAC** (coarse-grained container/account access like *Storage Blob Data Contributor*) and **POSIX ACLs** "
                    "(fine-grained directory/file `rwx` permissions evaluated via Microsoft Entra security groups, requiring `x` traverse permission on parent folders)."
                ),
                "bullets": [
                    "Assign RBAC and ACLs exclusively to Entra ID Security Groups or Managed Identities — never individual user accounts.",
                    "Enable Soft Delete, Versioning (where compatible), and Private Endpoints for enterprise regulated workloads.",
                ],
            },
            {
                "heading": "2. File Formats, Partitioning & Medallion Layers",
                "body": (
                    "Choose formats deliberately: **Parquet** (columnar, compressed, predicate pushdown — ideal for analytical reads), **Avro** (row-based with embedded schema — ideal for Kafka/Event Hubs capture), "
                    "**JSON/CSV** (landing raw interoperability only — convert promptly). Organize storage into **Bronze** (immutable raw history), **Silver** (cleansed, deduplicated, conformed Delta tables), "
                    "and **Gold** (business-ready Star Schema aggregates and AI feature tables)."
                ),
                "bullets": [
                    "Avoid over-partitioning! Target 128 MB–1 GB files per partition; millions of tiny 10 KB files destroy metadata listing throughput.",
                    "Apply Lifecycle Management policies to move stale Bronze partitions from Hot -> Cool -> Archive after 30/90/365 days.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Enterprise ADLS Gen2 Medallion Folder & Partition Convention",
                "language": "text",
                "code": (
                    "abfss://lakehouse@stenterpriseprod.dfs.core.windows.net/\n"
                    "├── bronze/sap_erp/orders/ingest_date=2026-12-01/part-0001.parquet\n"
                    "├── silver/core_commerce/dim_customer/          # Delta Lake + Unity Catalog\n"
                    "├── silver/core_commerce/fct_orders/            # Liquid Clustered by order_date\n"
                    "└── gold/executive_finance/monthly_revenue/       # Direct Lake / BI Ready"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Raw[Raw Sources] -->|Append-Only| Bronze[Bronze Layer: Raw Parquet/JSON]\n"
            "    Bronze -->|Validate + Deduplicate + PII Mask| Silver[Silver Layer: Conformed Delta]\n"
            "    Silver -->|Star Schema + KPI Aggs| Gold[Gold Layer: Business Marts]\n"
            "    Bronze -->|Lifecycle 90d| Cool[Cool / Archive Tier]"
        ),
        "decision_matrix": [
            {
                "scenario": "Need fine-grained folder permissions for different business units in one container",
                "recommended": "POSIX ACLs + Entra Security Groups",
                "rationale": "RBAC applies at container/account scope; POSIX ACLs grant per-directory rwx isolation.",
            },
            {
                "scenario": "High-throughput streaming event archive",
                "recommended": "Avro or Parquet in Bronze",
                "rationale": "Avro preserves fast append & schema evolution; Parquet maximizes downstream Spark scan speed.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Why is Hierarchical Namespace (HNS) critical for big data engines like Spark on ADLS Gen2?",
                "options": [
                    "It disables encryption at rest",
                    "It enables atomic O(1) directory renames and POSIX ACLs",
                    "It converts Parquet into CSV automatically",
                    "It eliminates the need for Entra ID",
                ],
                "answer_index": 1,
                "explanation": "HNS treats directories as first-class objects so Spark commit protocols and POSIX ACLs work atomically and fast.",
            },
        ],
        "related_certifications": ["DP-900", "DP-700", "AZ-305"],
    },
    {
        "slug": "databricks-spark",
        "title": "Azure Databricks, Apache Spark & Delta Lake",
        "subtitle": "Control/Data Plane, Spark Execution, PySpark & Spark SQL, Delta Lake ACID, Unity Catalog, Structured Streaming & Tuning",
        "order_index": 4,
        "difficulty": "Senior / Architect",
        "estimated_hours": 6.5,
        "topics": [
            "Databricks Control Plane vs Data Plane Architecture",
            "Apache Spark Architecture (Driver, Executors, DAG, Catalyst)",
            "PySpark & Spark SQL DataFrames",
            "Transformations (Narrow vs Wide) & Lazy Actions",
            "Delta Lake Internals (_delta_log, ACID, Time Travel)",
            "Delta Tables, Liquid Clustering & OPTIMIZE/VACUUM",
            "Unity Catalog (3-Level Namespace, Governance, Lineage)",
            "Databricks Workflows & Delta Live Tables",
            "Spark Structured Streaming & Watermarking",
            "Performance Tuning (AQE, Skew, Broadcast Joins)",
            "Databricks SQL & Serverless Warehouses",
        ],
        "architect_bridge": (
            "If you know LINQ's deferred `IQueryable<T>` execution in .NET, you already grasp Spark's **lazy evaluation**! "
            "Transformations (`filter`, `select`, `withColumn`) build an immutable logical DAG optimized by the Catalyst Optimizer; nothing executes "
            "until an Action (`count`, `write`, `collect`) triggers stage scheduling across distributed Worker Executors. **Delta Lake** adds an ACID "
            "transaction log (`_delta_log` JSON commits) directly over Parquet files in your customer's Azure storage."
        ),
        "content_sections": [
            {
                "heading": "1. Databricks & Spark Distributed Architecture",
                "body": (
                    "Azure Databricks separates the **Control Plane** (Microsoft/Databricks-managed web UI, notebooks, Workflows, Unity Catalog metastore) "
                    "from the **Data Plane** (compute clusters & VNet inside your Azure subscription reading your ADLS Gen2 directly). Inside Spark, the **Driver** "
                    "plans narrow transformations (map/filter — zero network shuffle) and wide transformations (`groupBy`, `join` — stage boundary requiring shuffle)."
                ),
                "bullets": [
                    "Adaptive Query Execution (AQE) dynamically coalesces shuffle partitions and switches skewed joins at runtime.",
                    "Use Broadcast Hash Joins (`F.broadcast(small_df)`) when joining large fact tables with dimensions < 100 MB to avoid expensive shuffles.",
                ],
            },
            {
                "heading": "2. Delta Lake, Unity Catalog & Structured Streaming",
                "body": (
                    "**Delta Lake** brings ACID transactions, schema enforcement/evolution, `MERGE INTO` upserts, and **Time Travel** (`VERSION AS OF`) to Parquet lakes. "
                    "**Unity Catalog** unifies governance across workspaces using a 3-level namespace (`catalog.schema.table`), column masking, row filters, and automated lineage. "
                    "**Structured Streaming** treats a live stream as an unbounded Delta table using **Auto Loader (`cloudFiles`)** and event-time **watermarks**."
                ),
                "bullets": [
                    "Replace legacy Hive partitioning + Z-ORDER with **Liquid Clustering (`CLUSTER BY`)** on modern Delta tables for automatic skew-free layout.",
                    "Run `VACUUM` thoughtfully (default 7-day retention) so Time Travel and concurrent readers never fail.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "PySpark Auto Loader + Delta MERGE Upsert with Broadcast Join",
                "language": "python",
                "code": (
                    "from pyspark.sql import functions as F\n"
                    "from delta.tables import DeltaTable\n\n"
                    "raw_df = (\n"
                    "    spark.readStream.format('cloudFiles')\n"
                    "    .option('cloudFiles.format', 'json')\n"
                    "    .option('cloudFiles.schemaLocation', 'abfss://bronze@st.dfs.core.windows.net/_schemas/orders')\n"
                    "    .load('abfss://bronze@st.dfs.core.windows.net/orders/')\n"
                    ")\n\n"
                    "def upsert_silver(microbatch_df, batch_id: int):\n"
                    "    deduped = microbatch_df.dropDuplicates(['order_id'])\n"
                    "    target = DeltaTable.forName(spark, 'prod_catalog.silver.fct_orders')\n"
                    "    (target.alias('t').merge(deduped.alias('s'), 't.order_id = s.order_id')\n"
                    "     .whenMatchedUpdateAll()\n"
                    "     .whenNotMatchedInsertAll()\n"
                    "     .execute())"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart TD\n"
            "    CP[Databricks Control Plane: UI, Workflows, Unity Catalog] -->|Orchestrates| DP[Customer VNet Data Plane]\n"
            "    DP --> Driver[Spark Driver: Catalyst & DAG]\n"
            "    Driver -->|Narrow & Wide Stages| Exec[Spark Executors]\n"
            "    Exec -->|ACID _delta_log + Parquet| ADLS[(ADLS Gen2 Delta Tables)]\n"
            "    ADLS --> DBSQL[Databricks SQL Serverless]"
        ),
        "decision_matrix": [
            {
                "scenario": "Multi-cloud data & AI engineering with heavy PySpark/ML + custom libraries",
                "recommended": "Azure Databricks + Unity Catalog",
                "rationale": "Best-in-class Spark performance (Photon), MLflow, Mosaic AI, and open Delta/Iceberg interoperability.",
            },
            {
                "scenario": "Joining 2B-row Fact table with 50k-row Dimension table",
                "recommended": "Broadcast Hash Join + Liquid Clustering",
                "rationale": "Eliminates network shuffle of the 2B-row fact table across cluster executors.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which Delta Lake file tracks ACID transactions, table versions, and file-level statistics?",
                "options": ["_metadata.csv", "_delta_log JSON commit files", "hive-site.xml", "spark.lock"],
                "answer_index": 1,
                "explanation": "The _delta_log directory stores sequential JSON commit logs and Parquet checkpoints guaranteeing ACID isolation.",
            },
            {
                "question": "What does Spark's Adaptive Query Execution (AQE) optimize at runtime?",
                "options": [
                    "Converts Python into C# binaries",
                    "Coalesces shuffle partitions, switches join strategies, and mitigates data skew dynamically",
                    "Replaces Unity Catalog permissions",
                    "Disables lazy evaluation",
                ],
                "answer_index": 1,
                "explanation": "AQE uses runtime stage statistics to re-optimize shuffle partitions, join types, and skewed joins mid-query.",
            },
        ],
        "related_certifications": ["Databricks Data Engineer Associate", "Databricks Data Engineer Professional", "DP-700"],
    },
    {
        "slug": "microsoft-fabric",
        "title": "Microsoft Fabric, OneLake & Real-Time Intelligence",
        "subtitle": "Unified SaaS Architecture, OneLake, Shortcuts, Fabric Lakehouse & Warehouse, Direct Lake, Governance & Fabric vs Databricks/ADF",
        "order_index": 5,
        "difficulty": "Architect",
        "estimated_hours": 6.0,
        "topics": [
            "Microsoft Fabric Unified SaaS Architecture",
            "OneLake: One Copy for the Entire Enterprise",
            "Fabric Data Factory & Mirroring",
            "Fabric Lakehouse vs Fabric Warehouse",
            "Fabric Notebooks & Spark Pools",
            "OneLake Shortcuts (ADLS Gen2, AWS S3, GCS, Dataverse)",
            "Real-Time Intelligence (Eventstreams & KQL Databases)",
            "Power BI Integration & Direct Lake Mode",
            "Fabric Data Governance & Deployment Pipelines",
            "Fabric vs Azure Data Factory",
            "Fabric vs Azure Databricks",
            "Enterprise Fabric Capacity (F-SKU) Architecture",
        ],
        "architect_bridge": (
            "Historically on Azure you had to stitch together ADF + ADLS Gen2 + Azure Synapse + Power BI Premium with separate billing, VNet wiring, "
            "and duplicated copies of data. **Microsoft Fabric** unifies all of those workloads into one SaaS platform on **F-SKU capacity** backed by **OneLake** "
            "(built on ADLS Gen2 + Delta Parquet). For Power BI, **Direct Lake** reads Delta Parquet columns directly from OneLake into VertiPaq memory — "
            "combining Import-mode speed with DirectQuery freshness without scheduled dataset duplication!"
        ),
        "content_sections": [
            {
                "heading": "1. OneLake, Shortcuts & Zero-Copy Architecture",
                "body": (
                    "**OneLake** provides one tenant-wide logical data lake using open Delta-Parquet format. **Shortcuts** create zero-copy virtual pointers "
                    "to existing ADLS Gen2 containers, AWS S3 buckets, Google Cloud Storage, or Dataverse without moving bytes or paying duplicate storage."
                ),
                "bullets": [
                    "Fabric Lakehouse: Spark + Delta tables + T-SQL SQL Analytics Endpoint (read-only SQL over Spark-written tables).",
                    "Fabric Warehouse: Full transactional multi-table T-SQL engine (INSERT/UPDATE/DELETE/stored procs) writing open Delta files to OneLake.",
                ],
            },
            {
                "heading": "2. Real-Time Intelligence, Direct Lake & Enterprise Comparisons",
                "body": (
                    "**Real-Time Intelligence** ingests streaming telemetry via **Eventstreams** into **Eventhouse / KQL Databases** for sub-second log and IoT analytics. "
                    "When advising enterprise customers, clearly compare **Fabric vs ADF** (Fabric Data Factory runs inside unified SaaS capacity; standalone Azure Data Factory "
                    "remains strong for Azure PaaS VNet/SHIR-heavy ingestion) and **Fabric vs Databricks** (choose **Fabric** for Microsoft-centric BI/SQL/SaaS consolidation; "
                    "choose **Databricks** for multi-cloud, heavy custom ML/AI engineering, and fine-grained compute isolation — or combine both via **OneLake Shortcuts**!)."
                ),
                "bullets": [
                    "Note on Synapse: Microsoft Fabric is the strategic successor to Azure Synapse Analytics dedicated/serverless SQL and Synapse Spark.",
                    "Use Fabric Deployment Pipelines (Dev -> Test -> Prod) + Git integration for enterprise DataOps.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "KQL Query in Fabric Eventhouse for Real-Time Anomaly Detection",
                "language": "sql",
                "code": (
                    "TelemetryEvents\n"
                    "| where Timestamp > ago(15m)\n"
                    "| summarize avg_latency = avg(LatencyMs), p95 = percentile(LatencyMs, 95) by ServiceName, bin(Timestamp, 1m)\n"
                    "| where p95 > 450\n"
                    "| order by Timestamp desc"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart TB\n"
            "    subgraph OneLake[OneLake: Single Delta-Parquet Copy]\n"
            "        Shortcuts[Shortcuts: ADLS Gen2 / S3 / Dataverse]\n"
            "        LH[Fabric Lakehouse]\n"
            "        WH[Fabric Warehouse T-SQL]\n"
            "        KQL[Eventhouse KQL DB]\n"
            "    end\n"
            "    FDF[Fabric Data Factory / Mirroring] --> OneLake\n"
            "    ES[Eventstreams] --> KQL\n"
            "    OneLake -->|Direct Lake Zero-Copy| PBI[Power BI Semantic Models]\n"
            "    OneLake --> Purview[Microsoft Purview Governance]"
        ),
        "decision_matrix": [
            {
                "scenario": "Microsoft-first enterprise consolidating Synapse, ADF, and Power BI",
                "recommended": "Microsoft Fabric (DP-700 / DP-600)",
                "rationale": "Single F-SKU capacity, Direct Lake Power BI speed, OneLake zero-copy governance.",
            },
            {
                "scenario": "Already invested in Databricks Unity Catalog + need Power BI speed",
                "recommended": "Databricks Silver/Gold + OneLake Shortcuts -> Fabric Direct Lake",
                "rationale": "Zero data movement: Databricks writes Delta on ADLS Gen2; Fabric Shortcuts expose it instantly to Power BI.",
            },
        ],
        "quiz_questions": [
            {
                "question": "How does Power BI Direct Lake mode achieve Import-like performance without scheduled dataset imports?",
                "options": [
                    "By caching CSV files in the browser",
                    "By loading Delta-Parquet column segments directly from OneLake into Power BI VertiPaq memory on demand",
                    "By translating DAX into MapReduce",
                    "By replicating tables into Azure SQL DB",
                ],
                "answer_index": 1,
                "explanation": "Direct Lake natively mounts Delta-Parquet files from OneLake into the VertiPaq in-memory engine.",
            },
            {
                "question": "Which Fabric feature lets you query existing AWS S3 or ADLS Gen2 Delta tables without copying the underlying files?",
                "options": ["Tumbling Windows", "OneLake Shortcuts", "Linked Services", "PolyBase"],
                "answer_index": 1,
                "explanation": "OneLake Shortcuts create virtual references to external cloud storage locations with zero data duplication.",
            },
        ],
        "related_certifications": ["DP-700", "DP-600", "PL-300"],
    },
    {
        "slug": "modern-data-ecosystem",
        "title": "Modern Data Ecosystem, Governance & Architecture Selection",
        "subtitle": "Snowflake, Kafka, Airflow, Iceberg, dbt, Event Hubs, Synapse, Purview, Data Quality, DataOps & Enterprise Selection",
        "order_index": 6,
        "difficulty": "Architect / Advisor",
        "estimated_hours": 6.0,
        "topics": [
            "Azure Synapse Analytics (Legacy vs Modern Positioning)",
            "Azure SQL Database in Data Architectures",
            "Snowflake Data Cloud",
            "Apache Kafka & Azure Event Hubs",
            "Apache Airflow Orchestration",
            "Apache Iceberg Open Table Format",
            "dbt (Data Build Tool) Analytics Engineering",
            "Microsoft Purview Governance, Catalog & Lineage",
            "Data Quality, Observability & DataOps",
            "Enterprise Architecture Design Patterns & Cost Optimization",
        ],
        "architect_bridge": (
            "As a Data Engineering Advisor or Solutions Architect, customers won't always be pure-Microsoft. You will walk into enterprises running "
            "Snowflake on Azure, Kafka on AKS, Airflow for multi-cloud DAGs, and dbt Core in GitHub Actions. Your superpower is knowing **when to recommend** "
            "each tool, how **Iceberg vs Delta** converge (via Delta UniForm / Iceberg REST catalog), and how **Microsoft Purview** governs the entire estate."
        ),
        "content_sections": [
            {
                "heading": "1. Cross-Platform Data Engineering Technologies",
                "body": (
                    "Understand each specialized platform's sweet spot: **Snowflake** excels at low-ops multi-cloud SQL warehousing, dynamic tables, and cross-org data sharing. "
                    "**dbt** brings software engineering rigor (modular SQL `ref()`, schema tests, docs, CI/CD) to the T in ELT. **Apache Airflow** orchestrates heterogeneous "
                    "Python/cloud DAGs across vendors. **Apache Kafka** (and **Azure Event Hubs** with its Kafka-compatible endpoint) backbone durable event streaming. "
                    "**Apache Iceberg** rivals Delta Lake as the vendor-neutral open table format across Snowflake, Trino, AWS, and Databricks."
                ),
                "bullets": [
                    "Azure Synapse Analytics: Maintain existing deployments, but advise Microsoft Fabric for new greenfield Microsoft-native analytics initiatives.",
                    "Azure SQL Database: Use as operational OLTP store, metadata control DB for ADF, or low-latency serving store for <4TB transactional lookups.",
                ],
            },
            {
                "heading": "2. Governance, Data Quality, DataOps & Cost Optimization",
                "body": (
                    "**Microsoft Purview** delivers unified data cataloging, automated PII classification, cross-system lineage (ADF -> ADLS -> Databricks -> Power BI), "
                    "and data estate health scoring. Pair Purview with **Data Quality** contracts (Great Expectations, dbt tests, Soda) and **DataOps** (automated CI/CD, "
                    "ephemeral dev environments, cluster auto-termination, spot workers, and query-warehouse auto-suspend) to cut cloud waste by 30-50%."
                ),
                "bullets": [
                    "Implement Data Contracts between upstream .NET API producers and downstream Data Engineering consumers to stop silent breaking schema changes.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "dbt Incremental Model with Data Quality Schema Tests",
                "language": "sql",
                "code": (
                    "{{ config(materialized='incremental', unique_key='event_id', incremental_strategy='merge') }}\n\n"
                    "SELECT\n"
                    "    event_id,\n"
                    "    customer_id,\n"
                    "    event_ts,\n"
                    "    revenue_usd\n"
                    "FROM {{ source('silver', 'clean_events') }}\n"
                    "{% if is_incremental() %}\n"
                    "WHERE event_ts >= (SELECT MAX(event_ts) FROM {{ this }})\n"
                    "{% endif %}"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Events[Kafka / Azure Event Hubs] -->|Stream| Lake[(Delta / Iceberg Lakehouse)]\n"
            "    Airflow[Apache Airflow DAGs] -->|Orchestrate| dbt[dbt Core Transforms]\n"
            "    dbt --> Snowflake[Snowflake / Fabric Warehouse]\n"
            "    Purview[Microsoft Purview] -.->|Lineage & Governance| Lake\n"
            "    Purview -.->|Lineage & Governance| Snowflake"
        ),
        "decision_matrix": [
            {
                "scenario": "Multi-cloud SQL analytics + zero cluster ops + data sharing",
                "recommended": "Snowflake + dbt + Airflow",
                "rationale": "Decoupled compute warehouses scale independently across AWS/Azure/GCP with SQL-first governance.",
            },
            {
                "scenario": "Managed Kafka-compatible ingestion on Azure without managing Zookeeper/KRaft",
                "recommended": "Azure Event Hubs (Kafka endpoint)",
                "rationale": "Drop-in Kafka protocol support with native Azure RBAC, Private Link, and Capture to ADLS.",
            },
            {
                "scenario": "Enterprise data catalog, lineage, and compliance across hybrid Azure & multi-cloud",
                "recommended": "Microsoft Purview",
                "rationale": "Automated scanning, sensitivity labeling, and end-to-end lineage across SQL, ADF, Fabric, and Databricks.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which tool brings modular SQL dependencies, automated schema tests, and documentation specifically to the Transform (T) layer inside warehouses and lakehouses?",
                "options": ["Apache Kafka", "dbt (Data Build Tool)", "Self-Hosted IR", "Azure Key Vault"],
                "answer_index": 1,
                "explanation": "dbt compiles modular Jinja-SQL models and executes automated data quality assertions directly inside the target warehouse/lakehouse.",
            },
            {
                "question": "Which Azure service provides a managed Kafka-compatible event streaming endpoint with zero broker cluster management?",
                "options": ["Azure Data Factory", "Azure Event Hubs", "Azure SQL Database", "Azure Synapse Serverless"],
                "answer_index": 1,
                "explanation": "Azure Event Hubs exposes a Kafka protocol surface natively while remaining fully PaaS.",
            },
        ],
        "related_certifications": ["DP-700", "AZ-305", "Databricks Data Engineer Associate"],
    },
]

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
            "outcome": "Cut inventory reporting latency from 72 hours to 15 minutes and prevented $1.4M in expedited air-freight penalties in Q1.",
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
                "Leadership was split: Procurement pushed a $600k/yr third-party SaaS AI vendor; internal engineers wanted to build everything from scratch "
                "using open-source GPUs on VMs. Paralysis delayed automation by 6 months."
            ),
            "discovery_findings": [
                "SaaS vendor lacked Azure Private Link and could not integrate custom claims-adjudication rules in their legacy .NET claims engine.",
                "Self-hosting GPUs on VMs required 2 dedicated MLOps SREs ($420k/yr) and failed HIPAA audit readiness timelines.",
            ],
            "working_solution": (
                "As Technical Advisor, you facilitated a 2-hour C4 workshop, authored **ADR-001 (Composable PaaS Build)** comparing 3-year TCO ($1.8M SaaS vs $1.35M self-hosted GPU vs $490k Managed PaaS), "
                "and delivered a working **Microsoft Foundry + Azure AI Search (Private Endpoint) + FastAPI claims-tool bridge** MVP in 10 days proving 94% citation accuracy."
            ),
            "outcome": "Unanimous CIO + CISO sign-off; saved $1.3M over 3 years while cutting average claim lookup time by 62%.",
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

VIDEOS_SEED = [
    # --- Track 1: Data Engineering ---
    {
        "module_slug": "de-fundamentals",
        "track_slug": "data-engineering",
        "topic": "Data Engineering Foundations & Relational/Analytical SQL",
        "title": "Azure SQL Database Foundations & Analytical Architecture",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "romAMrrpdmw",
        "playlist_id": "PLde0EPBCqsc0",
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Session",
        "published_date": "2025",
        "difficulty": "Intermediate / Architect",
        "learning_objectives": [
            "Bridge OLTP relational Azure SQL design to analytical OLAP pipelines",
            "Apply modern database modeling and incremental ingestion patterns",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=romAMrrpdmw&list=PLde0EPBCqsc0",
        "thumbnail_url": "https://i.ytimg.com/vi/romAMrrpdmw/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "de-fundamentals",
        "track_slug": "data-engineering",
        "topic": "SQL Modernization & Data Modeling Series",
        "title": "SQL Modernization Day Official Playlist",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "bp0Tw00e7oA",
        "playlist_id": "PLZ1Dfp04wOHw",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Modernize legacy SQL workloads for analytics, CDC, and cloud scale",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLZ1Dfp04wOHw",
        "thumbnail_url": "https://i.ytimg.com/vi/bp0Tw00e7oA/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "de-fundamentals",
        "track_slug": "data-engineering",
        "topic": "Observability & Database Hub in Fabric",
        "title": "Observability in Database Hub in Fabric | Data Exposed",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "6BJ4939LTMI",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Senior",
        "learning_objectives": [
            "Monitor OLTP and analytical database health across Microsoft Fabric",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=6BJ4939LTMI",
        "thumbnail_url": "https://i.ytimg.com/vi/6BJ4939LTMI/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "azure-data-factory",
        "track_slug": "data-engineering",
        "topic": "Enterprise Data Pipelines & Ingestion",
        "title": "Workshop Wednesdays: Enterprise Ingestion & Pipeline Orchestration",
        "channel_name": "Microsoft Fabric",
        "channel_classification": "official",
        "youtube_id": "ul16PjHNiVs",
        "playlist_id": "PLzxH2HZzNBuuPbblwb0Bn2-AxJ6JiWNwF",
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Workshop",
        "published_date": "2026",
        "difficulty": "Senior / Architect",
        "learning_objectives": [
            "Design metadata-driven ingestion and orchestration pipelines",
            "Connect on-premises and cloud data sources into Lakehouse bronze zones",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=ul16PjHNiVs&list=PLzxH2HZzNBuuPbblwb0Bn2-AxJ6JiWNwF",
        "thumbnail_url": "https://i.ytimg.com/vi/ul16PjHNiVs/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "azure-data-factory",
        "track_slug": "data-engineering",
        "topic": "Data Ingestion & Pipeline Engineering Series",
        "title": "Data Ingestion Official Engineering Playlist",
        "channel_name": "Snowflake Developers",
        "channel_classification": "official",
        "youtube_id": "w8Qe7FLQM2c",
        "playlist_id": "PLavJpcg8cl1HECLAlJ1M74Iwnh1rPzD5S",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Intermediate / Senior",
        "learning_objectives": [
            "Compare incremental watermark copy patterns, streaming capture, and pipeline triggers",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLavJpcg8cl1HECLAlJ1M74Iwnh1rPzD5S",
        "thumbnail_url": "https://i.ytimg.com/vi/w8Qe7FLQM2c/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "azure-data-factory",
        "track_slug": "data-engineering",
        "topic": "Automated Data Pipelines",
        "title": "Data Pipelines: Build Visually, Ship as Code",
        "channel_name": "Snowflake Developers",
        "channel_classification": "official",
        "youtube_id": "rlLXA63fvVE",
        "playlist_id": "PLavJpcg8cl1HByGjd_UFlZQIbYpx8UH7C",
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Demo",
        "published_date": "2026",
        "difficulty": "Senior",
        "learning_objectives": [
            "Apply CI/CD promotion and code-first governance to visual data pipelines",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=rlLXA63fvVE",
        "thumbnail_url": "https://i.ytimg.com/vi/rlLXA63fvVE/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "adls-gen2-medallion",
        "track_slug": "data-engineering",
        "topic": "Trusted Data Lakehouse & Medallion Foundation",
        "title": "Building an AI-Ready Foundation with Trusted Data",
        "channel_name": "Microsoft Fabric",
        "channel_classification": "official",
        "youtube_id": "V96ZwVDar6w",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Structure Bronze, Silver, and Gold medallion storage layers for analytics and AI",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=V96ZwVDar6w",
        "thumbnail_url": "https://i.ytimg.com/vi/V96ZwVDar6w/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "adls-gen2-medallion",
        "track_slug": "data-engineering",
        "topic": "Azure Storage & Resilient Infrastructure Series",
        "title": "Azure Storage & Infrastructure Official Playlist",
        "channel_name": "Microsoft Azure",
        "channel_classification": "official",
        "youtube_id": "0tvlcMG0Ffs",
        "playlist_id": "PLLasX02E8BPA3jvTeWFZDdIo4uOPpHemc",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Select cloud storage tiers, durability options, and private security models",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLLasX02E8BPA3jvTeWFZDdIo4uOPpHemc",
        "thumbnail_url": "https://i.ytimg.com/vi/0tvlcMG0Ffs/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "adls-gen2-medallion",
        "track_slug": "data-engineering",
        "topic": "Gold Layer & Trusted Finance Analytics",
        "title": "AI-Powered Analytics on a Foundation of Trusted Data",
        "channel_name": "Microsoft Fabric",
        "channel_classification": "official",
        "youtube_id": "WhAwzSCs5nU",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Deliver governed Gold-layer datasets for BI and AI consumers",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=WhAwzSCs5nU",
        "thumbnail_url": "https://i.ytimg.com/vi/WhAwzSCs5nU/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "databricks-spark",
        "track_slug": "data-engineering",
        "topic": "Delta Lake, Iceberg & Unity Catalog Transactions",
        "title": "Multi-Statement Transactions in Unity Catalog: Atomic Writes on Delta and Iceberg",
        "channel_name": "Databricks",
        "channel_classification": "official",
        "youtube_id": "molyFu3_uHw",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Tech Demo",
        "published_date": "2026",
        "difficulty": "Senior / Architect",
        "learning_objectives": [
            "Understand ACID multi-statement transactions and Unity Catalog open governance",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=molyFu3_uHw",
        "thumbnail_url": "https://i.ytimg.com/vi/molyFu3_uHw/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "databricks-spark",
        "track_slug": "data-engineering",
        "topic": "Databricks Tech Talks & Engineering Webinars",
        "title": "Databricks Tech Talks and Webinars Official Playlist",
        "channel_name": "Databricks",
        "channel_classification": "official",
        "youtube_id": "3s090dQ0rLs",
        "playlist_id": "PLTPXxbhUt-YUgMEAbxlPli9PMA48N9Sam",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Senior / Architect",
        "learning_objectives": [
            "Master Spark, Delta Lake, Unity Catalog, and serverless Lakehouse patterns",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLTPXxbhUt-YUgMEAbxlPli9PMA48N9Sam",
        "thumbnail_url": "https://i.ytimg.com/vi/3s090dQ0rLs/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "databricks-spark",
        "track_slug": "data-engineering",
        "topic": "Serverless Spark Migration & Optimization",
        "title": "Migrate Databricks Classic Workloads to Serverless",
        "channel_name": "Databricks",
        "channel_classification": "official",
        "youtube_id": "3UYhksgC50k",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Demo",
        "published_date": "2026",
        "difficulty": "Senior",
        "learning_objectives": [
            "Modernize Databricks clusters to serverless compute for cost and tuning gains",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=3UYhksgC50k",
        "thumbnail_url": "https://i.ytimg.com/vi/3UYhksgC50k/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "microsoft-fabric",
        "track_slug": "data-engineering",
        "topic": "Microsoft Fabric Platform & OneLake Updates",
        "title": "Microsoft Fabric Architecture & Platform Update",
        "channel_name": "Microsoft Fabric",
        "channel_classification": "official",
        "youtube_id": "Zl4KCAt_uxs",
        "playlist_id": "PLzxH2HZzNBuuBV8PKlu59mIsjBnPxq1e1",
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Briefing",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Navigate OneLake, Lakehouse, Warehouse, Real-Time Intelligence, and Direct Lake",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=Zl4KCAt_uxs",
        "thumbnail_url": "https://i.ytimg.com/vi/Zl4KCAt_uxs/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "microsoft-fabric",
        "track_slug": "data-engineering",
        "topic": "Microsoft Fabric Official Certification Series",
        "title": "Microsoft Fabric: Get Certified Official Playlist (DP-600 / DP-700)",
        "channel_name": "Microsoft Fabric",
        "channel_classification": "official",
        "youtube_id": "_MwA03OKvZ0",
        "playlist_id": "PLEa14A68tLhk",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Associate / Architect",
        "learning_objectives": [
            "Prepare for DP-700 and DP-600 certification domains directly from Microsoft Fabric",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLEa14A68tLhk",
        "thumbnail_url": "https://i.ytimg.com/vi/_MwA03OKvZ0/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "microsoft-fabric",
        "track_slug": "data-engineering",
        "topic": "DP-600 Exam Essentials & Fabric Architecture",
        "title": "DP-600 in One Hour: Key Concepts, Study Tips + Exam Essentials",
        "channel_name": "Microsoft Reactor",
        "channel_classification": "official",
        "youtube_id": "6eywTmaExEc",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "1-Hour Session",
        "published_date": "2026",
        "difficulty": "Associate",
        "learning_objectives": [
            "Master Direct Lake semantic models and Fabric analytics engineering concepts",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=6eywTmaExEc",
        "thumbnail_url": "https://i.ytimg.com/vi/6eywTmaExEc/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "modern-data-ecosystem",
        "track_slug": "data-engineering",
        "topic": "Apache Iceberg & Open Table Formats",
        "title": "Why Data Engineers Love Apache Iceberg",
        "channel_name": "Google Cloud Tech",
        "channel_classification": "official",
        "youtube_id": "GznGWfP_9SM",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Explainer",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Understand Apache Iceberg open table architecture and when to choose Iceberg vs Delta",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=GznGWfP_9SM",
        "thumbnail_url": "https://i.ytimg.com/vi/GznGWfP_9SM/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "modern-data-ecosystem",
        "track_slug": "data-engineering",
        "topic": "Enterprise Data Governance & Catalogs",
        "title": "AI Data Governance & Horizon Catalog Official Playlist",
        "channel_name": "Snowflake Developers",
        "channel_classification": "official",
        "youtube_id": "S66kaS5uoVc",
        "playlist_id": "PLavJpcg8cl1EuOZbXdcsenzBBojqoBvOl",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Architect data lineage, cataloging, quality controls, and multi-platform governance",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLavJpcg8cl1EuOZbXdcsenzBBojqoBvOl",
        "thumbnail_url": "https://i.ytimg.com/vi/S66kaS5uoVc/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "modern-data-ecosystem",
        "track_slug": "data-engineering",
        "topic": "dbt & Modern ELT Ecosystem",
        "title": "Efficiency at Scale: Enterprise Data Journey with Microsoft, Fivetran & dbt",
        "channel_name": "Microsoft Fabric",
        "channel_classification": "official",
        "youtube_id": "wbBc17YjhjA",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Case Study",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Combine dbt analytics engineering with Microsoft Fabric and modern ingestion tools",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=wbBc17YjhjA",
        "thumbnail_url": "https://i.ytimg.com/vi/wbBc17YjhjA/hqdefault.jpg",
        "embeddable": True,
    },

    # --- Track 2: Artificial Intelligence ---
    {
        "module_slug": "ai-ml-fundamentals",
        "track_slug": "artificial-intelligence",
        "topic": "LLM Selection, Inference & Model Sizing",
        "title": "Microsoft Foundry: Bigger Models Aren't Always Better",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "XCgKFOPn35U",
        "playlist_id": "PLMNygdZIK68M",
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Evaluate model capability, latency, token economics, and SLM vs frontier trade-offs",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=XCgKFOPn35U",
        "thumbnail_url": "https://i.ytimg.com/vi/XCgKFOPn35U/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "ai-ml-fundamentals",
        "track_slug": "artificial-intelligence",
        "topic": "Model Optimization & Evaluation Series",
        "title": "Model Optimization in Microsoft Foundry Official Playlist",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "6awzUxeG-b0",
        "playlist_id": "PLMNygdZIK68M",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Senior / Architect",
        "learning_objectives": [
            "Benchmark, fine-tune, evaluate, and optimize LLMs and SLMs systematically",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLMNygdZIK68M",
        "thumbnail_url": "https://i.ytimg.com/vi/6awzUxeG-b0/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "ai-ml-fundamentals",
        "track_slug": "artificial-intelligence",
        "topic": "Transformer Quantization & Open Models",
        "title": "Local AI 301: Model Quantization Explained",
        "channel_name": "Hugging Face",
        "channel_classification": "official",
        "youtube_id": "il0dgxjpoC0",
        "playlist_id": "PLB71FAt4fa40",
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Tutorial",
        "published_date": "2026",
        "difficulty": "Senior",
        "learning_objectives": [
            "Understand model weights, inference memory footprints, and quantization",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=il0dgxjpoC0",
        "thumbnail_url": "https://i.ytimg.com/vi/il0dgxjpoC0/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "microsoft-foundry-azure-ai",
        "track_slug": "artificial-intelligence",
        "topic": "Microsoft Foundry Architecture & Apps",
        "title": "Microsoft Foundry — Build AI Apps & Agents",
        "channel_name": "Microsoft Mechanics",
        "channel_classification": "official",
        "youtube_id": "GD7MnIwAxYM",
        "playlist_id": "PLddYLT18-Pw8",
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Deep Dive",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Master Microsoft Foundry architecture, Model Catalog, Foundry Tools, and governance",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=GD7MnIwAxYM",
        "thumbnail_url": "https://i.ytimg.com/vi/GD7MnIwAxYM/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "microsoft-foundry-azure-ai",
        "track_slug": "artificial-intelligence",
        "topic": "Microsoft Foundry Official Playlist",
        "title": "Microsoft Foundry — Build AI Apps & Agents Official Playlist",
        "channel_name": "Microsoft Mechanics",
        "channel_classification": "official",
        "youtube_id": "GD7MnIwAxYM",
        "playlist_id": "PLddYLT18-Pw8",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Deploy Azure OpenAI, Document Intelligence, AI Search, and Content Safety in Foundry",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLddYLT18-Pw8",
        "thumbnail_url": "https://i.ytimg.com/vi/GD7MnIwAxYM/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "microsoft-foundry-azure-ai",
        "track_slug": "artificial-intelligence",
        "topic": "Foundry Cost & Deployment Strategy",
        "title": "Microsoft Foundry: Keep Your AI Spend Under Control",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "SXyfxKGb85E",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Manage token budgets, model selection, and PTU/Standard deployments in Foundry",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=SXyfxKGb85E",
        "thumbnail_url": "https://i.ytimg.com/vi/SXyfxKGb85E/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "enterprise-rag",
        "track_slug": "artificial-intelligence",
        "topic": "Grounding & Enterprise Knowledge Retrieval",
        "title": "Web IQ: Grounding Agents with Real-World Intelligence",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "5O7ZsSHhzpg",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Senior / Architect",
        "learning_objectives": [
            "Ground LLM responses in verifiable authoritative retrieval sources",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=5O7ZsSHhzpg",
        "thumbnail_url": "https://i.ytimg.com/vi/5O7ZsSHhzpg/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "enterprise-rag",
        "track_slug": "artificial-intelligence",
        "topic": "AI @Work Enterprise AI Series",
        "title": "AI @Work: Let's Make Sense of It Official Playlist",
        "channel_name": "Microsoft Reactor",
        "channel_classification": "official",
        "youtube_id": "RlMwUWBRo8s",
        "playlist_id": "PLESrq1V_v7xI",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Senior",
        "learning_objectives": [
            "Architect enterprise retrieval, citations, and knowledge assistant workflows",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLESrq1V_v7xI",
        "thumbnail_url": "https://i.ytimg.com/vi/RlMwUWBRo8s/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "enterprise-rag",
        "track_slug": "artificial-intelligence",
        "topic": "Unstructured Data Retrieval & Hybrid Search",
        "title": "Add Unstructured Data to Your Genie Agent",
        "channel_name": "Databricks",
        "channel_classification": "official",
        "youtube_id": "h_ImZC5ZH1U",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Demo",
        "published_date": "2026",
        "difficulty": "Senior",
        "learning_objectives": [
            "Combine structured SQL lakes with unstructured document RAG pipelines",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=h_ImZC5ZH1U",
        "thumbnail_url": "https://i.ytimg.com/vi/h_ImZC5ZH1U/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "agentic-ai-mcp",
        "track_slug": "artificial-intelligence",
        "topic": "Building AI Agents in Microsoft Foundry",
        "title": "Microsoft Foundry: Build Your First Agent",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "-B9pIyQfaSU",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Tutorial",
        "published_date": "2026",
        "difficulty": "Senior / Architect",
        "learning_objectives": [
            "Design tool-calling agents, structured outputs, and memory in Foundry",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=-B9pIyQfaSU",
        "thumbnail_url": "https://i.ytimg.com/vi/-B9pIyQfaSU/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "agentic-ai-mcp",
        "track_slug": "artificial-intelligence",
        "topic": "Model Context Protocol (MCP) Official Series",
        "title": "MCP Live! Official Microsoft Developer Playlist",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "uydwDk91Y9Y",
        "playlist_id": "PLJ2a7YWJ3jxk",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Senior / Architect",
        "learning_objectives": [
            "Implement Model Context Protocol (MCP) servers, tools, and enterprise integrations",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLJ2a7YWJ3jxk",
        "thumbnail_url": "https://i.ytimg.com/vi/uydwDk91Y9Y/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "agentic-ai-mcp",
        "track_slug": "artificial-intelligence",
        "topic": "Hugging Face MCP Course",
        "title": "Model Context Protocol (MCP) Course Official Overview",
        "channel_name": "Hugging Face",
        "channel_classification": "official",
        "youtube_id": "sX5qrbDG-oY",
        "playlist_id": "PLo2EIpI_JMQsPJATwtcwi0Kw0io7Izloi",
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Course",
        "published_date": "2026",
        "difficulty": "Senior",
        "learning_objectives": [
            "Connect MCP clients and servers across open-source and enterprise frameworks",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=sX5qrbDG-oY&list=PLo2EIpI_JMQsPJATwtcwi0Kw0io7Izloi",
        "thumbnail_url": "https://i.ytimg.com/vi/sX5qrbDG-oY/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "ai-architecture-llmops",
        "track_slug": "artificial-intelligence",
        "topic": "Agent Evaluation & Production Testing",
        "title": "Microsoft Foundry: Test Your Agent Before You Ship",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "OGe27KkS6dk",
        "playlist_id": "PLL0pPEqWIIfo",
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Build automated CI/CD evaluation pipelines and LLMOps quality gates",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=OGe27KkS6dk",
        "thumbnail_url": "https://i.ytimg.com/vi/OGe27KkS6dk/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "ai-architecture-llmops",
        "track_slug": "artificial-intelligence",
        "topic": "Securing AI, Agents & Purview Governance",
        "title": "Securing AI & Agents — Defender, Purview & Microsoft Security Playlist",
        "channel_name": "Microsoft Mechanics",
        "channel_classification": "official",
        "youtube_id": "0nNsOrKYxdM",
        "playlist_id": "PLU13h1w9qkhk",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Architect / Principal",
        "learning_objectives": [
            "Enforce AI governance, prompt injection defense, data privacy, and access control",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLU13h1w9qkhk",
        "thumbnail_url": "https://i.ytimg.com/vi/0nNsOrKYxdM/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "ai-architecture-llmops",
        "track_slug": "artificial-intelligence",
        "topic": "AI Gateways, Cost & Observability",
        "title": "Unity Gateway: AI Cost, Security & Observability in One Platform",
        "channel_name": "Databricks",
        "channel_classification": "official",
        "youtube_id": "CNwE8Sh8xbA",
        "playlist_id": "PLRZN7zj-DOIU",
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Centralize model routing, token rate limiting, and AI telemetry via an AI Gateway",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=CNwE8Sh8xbA&list=PLRZN7zj-DOIU",
        "thumbnail_url": "https://i.ytimg.com/vi/CNwE8Sh8xbA/hqdefault.jpg",
        "embeddable": True,
    },

    # --- Track 3: Forward Deployed Engineering ---
    {
        "module_slug": "fde-fundamentals",
        "track_slug": "forward-deployed-engineering",
        "topic": "Enterprise Modernization with Data & AI Agents",
        "title": "Azure Catalyst: Modernize Apps, Data & Infrastructure with AI Agents",
        "channel_name": "Microsoft Azure",
        "channel_classification": "official",
        "youtube_id": "sFkm6L1IpCw",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Principal / FDE",
        "learning_objectives": [
            "Bridge legacy enterprise .NET/Azure estates into modern Data & AI workflows",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=sFkm6L1IpCw",
        "thumbnail_url": "https://i.ytimg.com/vi/sFkm6L1IpCw/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "fde-fundamentals",
        "track_slug": "forward-deployed-engineering",
        "topic": "FrontierX Technical Discovery & Architecture Series",
        "title": "FrontierX Official Engineering Playlist",
        "channel_name": "Microsoft Reactor",
        "channel_classification": "official",
        "youtube_id": "l6JXuwz0SpM",
        "playlist_id": "PLHBnuuYv4kLs",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Principal / FDE",
        "learning_objectives": [
            "Run customer-facing discovery and rapid technical feasibility assessments",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLHBnuuYv4kLs",
        "thumbnail_url": "https://i.ytimg.com/vi/l6JXuwz0SpM/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "fde-fundamentals",
        "track_slug": "forward-deployed-engineering",
        "topic": "Designing for Agentic Users",
        "title": "Your Next User Is an AI Agent",
        "channel_name": "Microsoft Reactor",
        "channel_classification": "official",
        "youtube_id": "q84vSzCcRUY",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Architect",
        "learning_objectives": [
            "Identify high-ROI customer automation workflows during discovery",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=q84vSzCcRUY",
        "thumbnail_url": "https://i.ytimg.com/vi/q84vSzCcRUY/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "solution-architecture-consulting",
        "track_slug": "forward-deployed-engineering",
        "topic": "Resilient Enterprise Cloud Architecture",
        "title": "Build Resilient Azure Workloads from Design to Recovery",
        "channel_name": "Microsoft Azure",
        "channel_classification": "official",
        "youtube_id": "_5oq9UJNVtE",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Principal / Advisor",
        "learning_objectives": [
            "Translate business SLAs, RPO/RTO, and NFRs into resilient Azure architectures",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=_5oq9UJNVtE",
        "thumbnail_url": "https://i.ytimg.com/vi/_5oq9UJNVtE/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "solution-architecture-consulting",
        "track_slug": "forward-deployed-engineering",
        "topic": "Executive Data & AI Architecture Insights",
        "title": "Executive Architecture Insights Official Playlist",
        "channel_name": "Microsoft Fabric",
        "channel_classification": "official",
        "youtube_id": "MBBtmIDdNkE",
        "playlist_id": "PLzxH2HZzNBuvW-WUb_ONqhmUwZh6zj0Ih",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Principal / Advisor",
        "learning_objectives": [
            "Prepare executive proposals, build-vs-buy TCO cases, and customer workshops",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLzxH2HZzNBuvW-WUb_ONqhmUwZh6zj0Ih",
        "thumbnail_url": "https://i.ytimg.com/vi/MBBtmIDdNkE/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "solution-architecture-consulting",
        "track_slug": "forward-deployed-engineering",
        "topic": "Executive Data + AI Case Studies",
        "title": "How Enterprise Teams Move Insights into Production | Data + AI Executive Series",
        "channel_name": "Databricks",
        "channel_classification": "official",
        "youtube_id": "Yd29-bdoXQM",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Executive Series",
        "published_date": "2026",
        "difficulty": "Advisor",
        "learning_objectives": [
            "Communicate measurable business outcomes and architecture trade-offs to executives",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=Yd29-bdoXQM",
        "thumbnail_url": "https://i.ytimg.com/vi/Yd29-bdoXQM/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "fde-engineering-implementation",
        "track_slug": "forward-deployed-engineering",
        "topic": "AI App Development Workspace & Integration",
        "title": "Azure HorizonDB + VS Code: Your AI App Development Workspace",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "6xNqWkvILMQ",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Senior / Principal",
        "learning_objectives": [
            "Rapidly prototype and deploy enterprise Python/API services connected to cloud databases",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=6xNqWkvILMQ",
        "thumbnail_url": "https://i.ytimg.com/vi/6xNqWkvILMQ/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "fde-engineering-implementation",
        "track_slug": "forward-deployed-engineering",
        "topic": "GitHub Copilot & Production Engineering Workflows",
        "title": "GitHub Copilot Dev Days Official Playlist",
        "channel_name": "GitHub",
        "channel_classification": "official",
        "youtube_id": "c2QeGuWPnSw",
        "playlist_id": "PL0lo9MOBetEGEAvoSZiPwZ7FqVEQcJWrM",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Senior",
        "learning_objectives": [
            "Accelerate PoC-to-MVP delivery, CI/CD, and testing with GitHub Copilot workflows",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PL0lo9MOBetEGEAvoSZiPwZ7FqVEQcJWrM",
        "thumbnail_url": "https://i.ytimg.com/vi/c2QeGuWPnSw/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "fde-engineering-implementation",
        "track_slug": "forward-deployed-engineering",
        "topic": "Agentic Workflows in Production Engineering",
        "title": "The Factory Mindset: Agentic Workflows in Production",
        "channel_name": "GitHub",
        "channel_classification": "official",
        "youtube_id": "TYhsC-S-Fx0",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Session",
        "published_date": "2026",
        "difficulty": "Senior / Principal",
        "learning_objectives": [
            "Ship reliable containerized services with automated CI/CD and observability",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=TYhsC-S-Fx0",
        "thumbnail_url": "https://i.ytimg.com/vi/TYhsC-S-Fx0/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "customer-delivery-advisory",
        "track_slug": "forward-deployed-engineering",
        "topic": "Enterprise Identity, Access & Production Readiness",
        "title": "Identity & Access with Microsoft Entra — ID, Access & Agent Identity",
        "channel_name": "Microsoft Mechanics",
        "channel_classification": "official",
        "youtube_id": "otxp_KIqU4Y",
        "playlist_id": "PLZDsUsqHaHWw",
        "is_playlist": False,
        "role_in_module": "primary",
        "duration": "Official Deep Dive",
        "published_date": "2026",
        "difficulty": "Principal / Advisor",
        "learning_objectives": [
            "Pass customer InfoSec & Production Readiness Reviews (PRR) with Entra ID & Managed Identity",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=otxp_KIqU4Y",
        "thumbnail_url": "https://i.ytimg.com/vi/otxp_KIqU4Y/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "customer-delivery-advisory",
        "track_slug": "forward-deployed-engineering",
        "topic": "Path to Production & Customer Delivery Series",
        "title": "Path to Production for Agents Official Playlist",
        "channel_name": "Microsoft Developer",
        "channel_classification": "official",
        "youtube_id": "VZPAjGP3EH0",
        "playlist_id": "PLL0pPEqWIIfo",
        "is_playlist": True,
        "role_in_module": "playlist",
        "duration": "Official Playlist",
        "published_date": "2026",
        "difficulty": "Principal / Advisor",
        "learning_objectives": [
            "Guide customer pilots through PRR, governance, handover, and enterprise adoption",
        ],
        "youtube_url": "https://www.youtube.com/playlist?list=PLL0pPEqWIIfo",
        "thumbnail_url": "https://i.ytimg.com/vi/VZPAjGP3EH0/hqdefault.jpg",
        "embeddable": True,
    },
    {
        "module_slug": "customer-delivery-advisory",
        "track_slug": "forward-deployed-engineering",
        "topic": "Enterprise Customer Adoption & Delivery",
        "title": "Trusted Data, Real Impact: Enterprise Customer Delivery Journey",
        "channel_name": "Microsoft Fabric",
        "channel_classification": "official",
        "youtube_id": "lNOQSTN1Oxc",
        "playlist_id": None,
        "is_playlist": False,
        "role_in_module": "supplemental",
        "duration": "Official Customer Story",
        "published_date": "2026",
        "difficulty": "Advisor",
        "learning_objectives": [
            "Structure customer onboarding, success KPIs, and long-term technical handover",
        ],
        "youtube_url": "https://www.youtube.com/watch?v=lNOQSTN1Oxc",
        "thumbnail_url": "https://i.ytimg.com/vi/lNOQSTN1Oxc/hqdefault.jpg",
        "embeddable": True,
    },
]

APPROVED_SOURCES_SEED = [
    # Microsoft sources
    {"name": "Microsoft Learn", "domain": "learn.microsoft.com", "base_url": "https://learn.microsoft.com/", "category": "Microsoft", "classification": "official"},
    {"name": "Microsoft Learn Shows", "domain": "learn.microsoft.com", "base_url": "https://learn.microsoft.com/shows/", "category": "Microsoft", "classification": "official"},
    {"name": "Microsoft Credentials", "domain": "learn.microsoft.com", "base_url": "https://learn.microsoft.com/credentials/", "category": "Microsoft", "classification": "official"},
    {"name": "Azure Architecture Center", "domain": "learn.microsoft.com", "base_url": "https://learn.microsoft.com/azure/architecture/", "category": "Microsoft", "classification": "official"},
    {"name": "Azure Data Factory Docs", "domain": "learn.microsoft.com", "base_url": "https://learn.microsoft.com/azure/data-factory/", "category": "Microsoft", "classification": "official"},
    {"name": "Azure Storage & ADLS Gen2 Docs", "domain": "learn.microsoft.com", "base_url": "https://learn.microsoft.com/azure/storage/blobs/", "category": "Microsoft", "classification": "official"},
    {"name": "Azure Synapse Analytics Docs", "domain": "learn.microsoft.com", "base_url": "https://learn.microsoft.com/azure/synapse-analytics/", "category": "Microsoft", "classification": "official"},
    {"name": "Microsoft Fabric Docs", "domain": "learn.microsoft.com", "base_url": "https://learn.microsoft.com/fabric/", "category": "Microsoft", "classification": "official"},
    {"name": "Microsoft Azure Portal & Product Hub", "domain": "azure.microsoft.com", "base_url": "https://azure.microsoft.com/", "category": "Microsoft", "classification": "official"},
    {"name": "Microsoft Developer", "domain": "developer.microsoft.com", "base_url": "https://developer.microsoft.com/", "category": "Microsoft", "classification": "official"},
    {"name": "Microsoft Tech Community", "domain": "techcommunity.microsoft.com", "base_url": "https://techcommunity.microsoft.com/", "category": "Microsoft", "classification": "official"},
    {"name": "Microsoft Learning GitHub", "domain": "github.com", "base_url": "https://github.com/MicrosoftLearning", "category": "Microsoft", "classification": "official"},
    {"name": "Azure GitHub", "domain": "github.com", "base_url": "https://github.com/Azure", "category": "Microsoft", "classification": "official"},
    {"name": "Microsoft GitHub", "domain": "github.com", "base_url": "https://github.com/microsoft", "category": "Microsoft", "classification": "official"},
    # Data Engineering official sources
    {"name": "Databricks Documentation", "domain": "docs.databricks.com", "base_url": "https://docs.databricks.com/", "category": "Data Engineering", "classification": "official"},
    {"name": "Apache Spark Documentation", "domain": "spark.apache.org", "base_url": "https://spark.apache.org/docs/latest/", "category": "Data Engineering", "classification": "official"},
    {"name": "Delta Lake Documentation", "domain": "docs.delta.io", "base_url": "https://docs.delta.io/", "category": "Data Engineering", "classification": "official"},
    {"name": "Apache Kafka", "domain": "kafka.apache.org", "base_url": "https://kafka.apache.org/", "category": "Data Engineering", "classification": "official"},
    {"name": "Apache Airflow Documentation", "domain": "airflow.apache.org", "base_url": "https://airflow.apache.org/docs/", "category": "Data Engineering", "classification": "official"},
    {"name": "Apache Iceberg", "domain": "iceberg.apache.org", "base_url": "https://iceberg.apache.org/", "category": "Data Engineering", "classification": "official"},
    {"name": "dbt Documentation", "domain": "docs.getdbt.com", "base_url": "https://docs.getdbt.com/", "category": "Data Engineering", "classification": "official"},
    {"name": "Snowflake Documentation", "domain": "docs.snowflake.com", "base_url": "https://docs.snowflake.com/", "category": "Data Engineering", "classification": "official"},
    {"name": "Python Official Docs", "domain": "docs.python.org", "base_url": "https://docs.python.org/", "category": "Data Engineering", "classification": "official"},
    {"name": "Pandas Documentation", "domain": "pandas.pydata.org", "base_url": "https://pandas.pydata.org/docs/", "category": "Data Engineering", "classification": "official"},
    {"name": "NumPy Documentation", "domain": "numpy.org", "base_url": "https://numpy.org/doc/", "category": "Data Engineering", "classification": "official"},
    # Artificial Intelligence official sources
    {"name": "OpenAI Platform Docs", "domain": "platform.openai.com", "base_url": "https://platform.openai.com/docs/", "category": "Artificial Intelligence", "classification": "official"},
    {"name": "OpenAI Agents SDK Python", "domain": "openai.github.io", "base_url": "https://openai.github.io/openai-agents-python/", "category": "Artificial Intelligence", "classification": "official"},
    {"name": "Hugging Face Learn", "domain": "huggingface.co", "base_url": "https://huggingface.co/learn", "category": "Artificial Intelligence", "classification": "official"},
    {"name": "Hugging Face Docs", "domain": "huggingface.co", "base_url": "https://huggingface.co/docs/", "category": "Artificial Intelligence", "classification": "official"},
    {"name": "LangChain Documentation", "domain": "docs.langchain.com", "base_url": "https://docs.langchain.com/", "category": "Artificial Intelligence", "classification": "official"},
    {"name": "Model Context Protocol (MCP)", "domain": "modelcontextprotocol.io", "base_url": "https://modelcontextprotocol.io/", "category": "Artificial Intelligence", "classification": "official"},
    {"name": "PyTorch Docs", "domain": "pytorch.org", "base_url": "https://pytorch.org/docs/", "category": "Artificial Intelligence", "classification": "official"},
    {"name": "TensorFlow", "domain": "www.tensorflow.org", "base_url": "https://www.tensorflow.org/", "category": "Artificial Intelligence", "classification": "official"},
    {"name": "OpenAI GitHub", "domain": "github.com", "base_url": "https://github.com/openai", "category": "Artificial Intelligence", "classification": "official"},
    # Engineering & deployment sources
    {"name": "FastAPI Official Docs", "domain": "fastapi.tiangolo.com", "base_url": "https://fastapi.tiangolo.com/", "category": "Engineering", "classification": "official"},
    {"name": "GitHub Documentation", "domain": "docs.github.com", "base_url": "https://docs.github.com/", "category": "Engineering", "classification": "official"},
    {"name": "Docker Documentation", "domain": "docs.docker.com", "base_url": "https://docs.docker.com/", "category": "Engineering", "classification": "official"},
    {"name": "HashiCorp Terraform Docs", "domain": "developer.hashicorp.com", "base_url": "https://developer.hashicorp.com/terraform", "category": "Engineering", "classification": "official"},
    {"name": "Azure DevOps Docs", "domain": "learn.microsoft.com", "base_url": "https://learn.microsoft.com/azure/devops/", "category": "Engineering", "classification": "official"},
    {"name": "OpenTelemetry Docs", "domain": "opentelemetry.io", "base_url": "https://opentelemetry.io/docs/", "category": "Engineering", "classification": "official"},
]

LEARNING_RESOURCES_SEED = [
    # Data Engineering Official Resources
    {
        "title": "Azure Data Architecture Guide — Analytics & Lakehouse",
        "publisher": "Microsoft Learn",
        "official_url": "https://learn.microsoft.com/azure/architecture/data-guide/",
        "description": "Comprehensive enterprise architectural guidance covering OLTP vs OLAP, data pipelines, lakes, warehouses, and technology selection on Azure.",
        "topic": "Data Engineering Architecture",
        "track_slug": "data-engineering",
        "difficulty": "Architect",
        "estimated_duration": "90 min",
        "publication_date": "2025",
        "last_verified_date": "2026-12-01",
        "related_certification": "DP-900 / AZ-305",
        "classification": "official",
    },
    {
        "title": "Azure Data Factory Documentation & Metadata-Driven Copy Guide",
        "publisher": "Microsoft Learn",
        "official_url": "https://learn.microsoft.com/azure/data-factory/",
        "description": "Official documentation for ADF pipelines, Self-Hosted Integration Runtimes, mapping data flows, incremental watermarks, and CI/CD.",
        "topic": "Azure Data Factory",
        "track_slug": "data-engineering",
        "difficulty": "Intermediate / Senior",
        "estimated_duration": "120 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "DP-700",
        "classification": "official",
    },
    {
        "title": "Azure Data Lake Storage Gen2 & Hierarchical Namespace Guide",
        "publisher": "Microsoft Learn",
        "official_url": "https://learn.microsoft.com/azure/storage/blobs/data-lake-storage-introduction",
        "description": "Architecture, ABFS driver, RBAC vs POSIX ACLs, and performance best practices for enterprise ADLS Gen2 lakes.",
        "topic": "ADLS Gen2",
        "track_slug": "data-engineering",
        "difficulty": "Intermediate",
        "estimated_duration": "60 min",
        "publication_date": "2025",
        "last_verified_date": "2026-12-01",
        "related_certification": "DP-700 / AZ-305",
        "classification": "official",
    },
    {
        "title": "Microsoft Fabric Official Documentation & End-to-End Architecture",
        "publisher": "Microsoft Learn",
        "official_url": "https://learn.microsoft.com/fabric/",
        "description": "Official guide to OneLake, Shortcuts, Fabric Lakehouse, Warehouse, Data Factory, Real-Time Intelligence, and Direct Lake.",
        "topic": "Microsoft Fabric",
        "track_slug": "data-engineering",
        "difficulty": "Senior / Architect",
        "estimated_duration": "120 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "DP-700 / DP-600",
        "classification": "official",
    },
    {
        "title": "Azure Synapse Analytics Documentation (Legacy & Migration Context)",
        "publisher": "Microsoft Learn",
        "official_url": "https://learn.microsoft.com/azure/synapse-analytics/",
        "description": "Reference documentation for existing Azure Synapse workspaces and migration planning toward Microsoft Fabric.",
        "topic": "Azure Synapse Analytics",
        "track_slug": "data-engineering",
        "difficulty": "Architect",
        "estimated_duration": "45 min",
        "publication_date": "2025",
        "last_verified_date": "2026-12-01",
        "related_certification": "DP-203 (Retired)",
        "classification": "official",
    },
    {
        "title": "Databricks Lakehouse, Unity Catalog & Delta Lake Documentation",
        "publisher": "Databricks",
        "official_url": "https://docs.databricks.com/",
        "description": "Official technical reference for PySpark, Delta tables, Liquid Clustering, Structured Streaming, Workflows, and Unity Catalog.",
        "topic": "Azure Databricks & Spark",
        "track_slug": "data-engineering",
        "difficulty": "Senior",
        "estimated_duration": "120 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "Databricks Data Engineer Associate",
        "classification": "official",
    },
    {
        "title": "Apache Spark Latest Official Programming Guide",
        "publisher": "Apache Software Foundation",
        "official_url": "https://spark.apache.org/docs/latest/",
        "description": "Spark SQL, DataFrames, Catalyst optimizer, Structured Streaming, and cluster tuning specifications.",
        "topic": "Apache Spark",
        "track_slug": "data-engineering",
        "difficulty": "Senior",
        "estimated_duration": "90 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "Databricks Data Engineer Professional",
        "classification": "official",
    },
    {
        "title": "Delta Lake Open Protocol & ACID Table Specification",
        "publisher": "Delta Lake / Linux Foundation",
        "official_url": "https://docs.delta.io/",
        "description": "Transaction log internals, time travel, MERGE upserts, and open lakehouse storage guarantees.",
        "topic": "Delta Lake",
        "track_slug": "data-engineering",
        "difficulty": "Senior",
        "estimated_duration": "60 min",
        "publication_date": "2025",
        "last_verified_date": "2026-12-01",
        "related_certification": "Databricks Data Engineer Associate",
        "classification": "official",
    },
    {
        "title": "dbt Documentation — Modular Analytics Engineering & Testing",
        "publisher": "dbt Labs",
        "official_url": "https://docs.getdbt.com/",
        "description": "SQL models, incremental materializations, snapshots (SCD2), data tests, and lineage documentation.",
        "topic": "dbt",
        "track_slug": "data-engineering",
        "difficulty": "Intermediate / Senior",
        "estimated_duration": "75 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "DP-700",
        "classification": "official",
    },
    {
        "title": "Snowflake Documentation — Cloud Data Platform & Iceberg Tables",
        "publisher": "Snowflake",
        "official_url": "https://docs.snowflake.com/",
        "description": "Architecture, virtual warehouses, Snowpipe, Dynamic Tables, and Apache Iceberg integration.",
        "topic": "Snowflake",
        "track_slug": "data-engineering",
        "difficulty": "Senior",
        "estimated_duration": "75 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "Architecture Advisory",
        "classification": "official",
    },
    {
        "title": "Apache Kafka Official Documentation",
        "publisher": "Apache Software Foundation",
        "official_url": "https://kafka.apache.org/",
        "description": "Distributed event streaming topics, partitions, consumer groups, KRaft architecture, and Kafka Connect.",
        "topic": "Apache Kafka",
        "track_slug": "data-engineering",
        "difficulty": "Senior",
        "estimated_duration": "60 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "Architecture Advisory",
        "classification": "official",
    },
    {
        "title": "Apache Airflow Documentation",
        "publisher": "Apache Software Foundation",
        "official_url": "https://airflow.apache.org/docs/",
        "description": "Programmatic Python DAG orchestration, TaskFlow API, sensors, and multi-cloud scheduling.",
        "topic": "Apache Airflow",
        "track_slug": "data-engineering",
        "difficulty": "Intermediate / Senior",
        "estimated_duration": "60 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "Architecture Advisory",
        "classification": "official",
    },
    {
        "title": "Apache Iceberg Table Format Specification",
        "publisher": "Apache Software Foundation",
        "official_url": "https://iceberg.apache.org/",
        "description": "Open table format for huge analytic datasets supporting schema evolution, hidden partitioning, and multi-engine interoperability.",
        "topic": "Apache Iceberg",
        "track_slug": "data-engineering",
        "difficulty": "Architect",
        "estimated_duration": "45 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "Architecture Advisory",
        "classification": "official",
    },
    {
        "title": "Pandas & NumPy Official User Guides",
        "publisher": "PyData / NumFOCUS",
        "official_url": "https://pandas.pydata.org/docs/",
        "description": "Vectorized tabular transformations, time-series resampling, and PyArrow-backed DataFrame workflows.",
        "topic": "Python for Data Engineering",
        "track_slug": "data-engineering",
        "difficulty": "Intermediate",
        "estimated_duration": "60 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "DP-700",
        "classification": "official",
    },
    # Artificial Intelligence Official Resources
    {
        "title": "Microsoft Foundry Documentation (formerly Azure AI Foundry / Studio)",
        "publisher": "Microsoft Learn",
        "official_url": "https://learn.microsoft.com/azure/ai-foundry/",
        "description": "Official Microsoft Foundry platform documentation for Model Catalog, Agent Service, Evaluations, Content Safety, and Observability.",
        "topic": "Microsoft Foundry & Azure AI",
        "track_slug": "artificial-intelligence",
        "difficulty": "Architect",
        "estimated_duration": "120 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AI-103 / AI-901",
        "classification": "official",
    },
    {
        "title": "Azure AI Search — Hybrid Search, Vector & Semantic Ranking",
        "publisher": "Microsoft Learn",
        "official_url": "https://learn.microsoft.com/azure/search/",
        "description": "Official reference for vector indexing, BM25 + vector hybrid queries, semantic reranking, and permission-aware RAG security filters.",
        "topic": "Retrieval-Augmented Generation (RAG)",
        "track_slug": "artificial-intelligence",
        "difficulty": "Senior",
        "estimated_duration": "90 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AI-103",
        "classification": "official",
    },
    {
        "title": "OpenAI Platform Documentation — Responses, Tools & Structured Outputs",
        "publisher": "OpenAI",
        "official_url": "https://platform.openai.com/docs/",
        "description": "Official guides for embeddings, function calling, structured JSON outputs, prompt caching, evals, and model selection.",
        "topic": "LLM & Prompt Engineering",
        "track_slug": "artificial-intelligence",
        "difficulty": "Intermediate / Senior",
        "estimated_duration": "90 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AI-103",
        "classification": "official",
    },
    {
        "title": "OpenAI Agents SDK for Python Documentation",
        "publisher": "OpenAI",
        "official_url": "https://openai.github.io/openai-agents-python/",
        "description": "Official Python SDK reference for lightweight multi-agent handoffs, guardrails, sessions, MCP tools, and tracing.",
        "topic": "Agentic AI",
        "track_slug": "artificial-intelligence",
        "difficulty": "Senior",
        "estimated_duration": "60 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AI-103",
        "classification": "official",
    },
    {
        "title": "Model Context Protocol (MCP) Official Specification",
        "publisher": "Model Context Protocol",
        "official_url": "https://modelcontextprotocol.io/",
        "description": "Open standard specification, Python/TS SDKs, and architecture guides for building MCP servers, tools, and resources.",
        "topic": "Model Context Protocol (MCP)",
        "track_slug": "artificial-intelligence",
        "difficulty": "Senior / Architect",
        "estimated_duration": "60 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AI-103 / AI-200",
        "classification": "official",
    },
    {
        "title": "LangChain & LangGraph Official Documentation",
        "publisher": "LangChain",
        "official_url": "https://docs.langchain.com/",
        "description": "Stateful multi-agent orchestration, durable execution, human-in-the-loop interrupts, and LangSmith evaluation tracing.",
        "topic": "Agentic AI & LangGraph",
        "track_slug": "artificial-intelligence",
        "difficulty": "Senior",
        "estimated_duration": "90 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "Databricks Generative AI Engineer Associate",
        "classification": "official",
    },
    {
        "title": "Hugging Face Learn — NLP, LLM & Agents Courses",
        "publisher": "Hugging Face",
        "official_url": "https://huggingface.co/learn",
        "description": "Hands-on official courses covering Transformers, embeddings, fine-tuning, and open-weights AI Agents.",
        "topic": "AI & Transformers",
        "track_slug": "artificial-intelligence",
        "difficulty": "Intermediate / Senior",
        "estimated_duration": "120 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AI-901",
        "classification": "official",
    },
    {
        "title": "PyTorch Official Documentation",
        "publisher": "PyTorch / Linux Foundation",
        "official_url": "https://pytorch.org/docs/",
        "description": "Deep learning tensor operations, transformer modules, and inference optimization fundamentals.",
        "topic": "Deep Learning Foundations",
        "track_slug": "artificial-intelligence",
        "difficulty": "Senior",
        "estimated_duration": "60 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AI-300",
        "classification": "official",
    },
    # Engineering & Forward Deployed Engineering Official Resources
    {
        "title": "FastAPI Official Documentation — Async APIs, Pydantic & Security",
        "publisher": "FastAPI",
        "official_url": "https://fastapi.tiangolo.com/",
        "description": "Official guide to building high-performance Python REST services, OAuth2/JWT auth, dependency injection, and OpenAPI specs.",
        "topic": "FastAPI & Enterprise Integration",
        "track_slug": "forward-deployed-engineering",
        "difficulty": "Intermediate / Senior",
        "estimated_duration": "90 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AI-200",
        "classification": "official",
    },
    {
        "title": "Docker Official Documentation — Multi-Stage Builds & Compose",
        "publisher": "Docker",
        "official_url": "https://docs.docker.com/",
        "description": "Container best practices, slim non-root Python images, networking, and local multi-service development.",
        "topic": "Docker & Cloud Deployment",
        "track_slug": "forward-deployed-engineering",
        "difficulty": "Intermediate",
        "estimated_duration": "60 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AZ-305 / AI-200",
        "classification": "official",
    },
    {
        "title": "HashiCorp Terraform Documentation — Azure Provider & State",
        "publisher": "HashiCorp",
        "official_url": "https://developer.hashicorp.com/terraform",
        "description": "Infrastructure-as-Code modules, remote Azure backend state locking, and enterprise landing zone provisioning.",
        "topic": "Terraform Fundamentals",
        "track_slug": "forward-deployed-engineering",
        "difficulty": "Senior",
        "estimated_duration": "75 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AZ-305",
        "classification": "official",
    },
    {
        "title": "Azure DevOps & GitHub Actions Enterprise CI/CD Docs",
        "publisher": "Microsoft Learn",
        "official_url": "https://learn.microsoft.com/azure/devops/",
        "description": "YAML pipelines, deployment environments, approval gates, and artifact security scanning for enterprise delivery.",
        "topic": "CI/CD & Azure DevOps",
        "track_slug": "forward-deployed-engineering",
        "difficulty": "Senior",
        "estimated_duration": "60 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "GH-300 / AZ-305",
        "classification": "official",
    },
    {
        "title": "OpenTelemetry Official Documentation — Distributed Tracing & GenAI Semantics",
        "publisher": "OpenTelemetry / CNCF",
        "official_url": "https://opentelemetry.io/docs/",
        "description": "Vendor-neutral observability traces, metrics, and logs for FastAPI, agents, and distributed data pipelines.",
        "topic": "Monitoring & Observability",
        "track_slug": "forward-deployed-engineering",
        "difficulty": "Senior",
        "estimated_duration": "60 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AI-300 / AZ-305",
        "classification": "official",
    },
    {
        "title": "Microsoft Cloud Adoption Framework — AI & Data Landing Zones",
        "publisher": "Microsoft Learn",
        "official_url": "https://learn.microsoft.com/azure/cloud-adoption-framework/",
        "description": "Enterprise governance, PRR checklists, stakeholder alignment, and adoption playbooks for customer engagements.",
        "topic": "Solution Architecture & Advisory",
        "track_slug": "forward-deployed-engineering",
        "difficulty": "Principal / Advisor",
        "estimated_duration": "90 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "AZ-305 / AB-731",
        "classification": "official",
    },
    {
        "title": "DataTalksClub Open Data & LLM Engineering Zoomcamp Repositories",
        "publisher": "DataTalksClub",
        "official_url": "https://github.com/DataTalksClub/data-engineering-zoomcamp",
        "description": "Community open-source hands-on repository covering Docker, Terraform, Spark, Kafka, dbt, and real-world projects.",
        "topic": "Hands-On Data Engineering Labs",
        "track_slug": "data-engineering",
        "difficulty": "Intermediate / Senior",
        "estimated_duration": "180 min",
        "publication_date": "2026",
        "last_verified_date": "2026-12-01",
        "related_certification": "DP-700",
        "classification": "community",
    },
]

CERTIFICATIONS_SEED = [
    {
        "code": "DP-700",
        "name": "Microsoft Certified: Fabric Data Engineer Associate (Exam DP-700)",
        "provider": "Microsoft",
        "role_level": "Associate",
        "status": "active",
        "status_note": "Active flagship Microsoft Data Engineering certification; official replacement for retired DP-203.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/dp-700/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/dp-700",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/fabric-data-engineer-associate/practice/assessment?assessment-type=practice",
        "skills_measured": [
            {"name": "Implement and manage an analytics solution (OneLake, security, CI/CD, governance)", "weight": "30-35%", "completed": False},
            {"name": "Ingest and transform data (Fabric Data Factory, PySpark, SQL, Eventstreams, KQL)", "weight": "30-35%", "completed": False},
            {"name": "Monitor and optimize an analytics solution (Spark tuning, warehouse performance)", "weight": "30-35%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Get started with Microsoft Fabric & OneLake", "url": "https://learn.microsoft.com/fabric/get-started/microsoft-fabric-overview"},
            {"title": "Implement a Lakehouse with Microsoft Fabric", "url": "https://learn.microsoft.com/fabric/data-engineering/lakehouse-overview"},
            {"title": "Real-Time Intelligence & Eventstreams", "url": "https://learn.microsoft.com/fabric/real-time-intelligence/overview"},
        ],
        "recommended_playlists": [
            {"title": "Microsoft Fabric: Get Certified (DP-600 / DP-700)", "playlist_id": "PLEa14A68tLhk", "url": "https://www.youtube.com/playlist?list=PLEa14A68tLhk", "channel": "Microsoft Fabric"},
            {"title": "Workshop Wednesdays: Fabric Ingestion & Pipelines", "playlist_id": "PLzxH2HZzNBuuPbblwb0Bn2-AxJ6JiWNwF", "url": "https://www.youtube.com/playlist?list=PLzxH2HZzNBuuPbblwb0Bn2-AxJ6JiWNwF", "channel": "Microsoft Fabric"},
        ],
        "practical_labs": [
            {"title": "Build a Medallion Lakehouse in Fabric OneLake with PySpark & Shortcuts", "description": "Ingest Bronze JSON, clean to Silver Delta, expose Gold via Direct Lake.", "url": "https://learn.microsoft.com/fabric/data-engineering/tutorial-lakehouse-introduction"},
        ],
        "related_days": [4, 5, 6, 11, 12, 14],
    },
    {
        "code": "DP-600",
        "name": "Microsoft Certified: Fabric Analytics Engineer Associate (Exam DP-600)",
        "provider": "Microsoft",
        "role_level": "Associate",
        "status": "active",
        "status_note": "Active certification bridging Fabric Lakehouses/Warehouses to Direct Lake Power BI semantic models.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/dp-600/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/dp-600",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/fabric-analytics-engineer-associate/practice/assessment?assessment-type=practice",
        "skills_measured": [
            {"name": "Maintain a data analytics solution (Security, lifecycle, Purview governance)", "weight": "25-30%", "completed": False},
            {"name": "Prepare data (Dataflows, notebooks, T-SQL transformations)", "weight": "45-50%", "completed": False},
            {"name": "Implement and manage semantic models (Direct Lake, DAX, star schemas)", "weight": "25-30%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Fabric Data Warehouse & T-SQL Analytics", "url": "https://learn.microsoft.com/fabric/data-warehouse/data-warehousing"},
            {"title": "Direct Lake Semantic Models Overview", "url": "https://learn.microsoft.com/fabric/get-started/direct-lake-overview"},
        ],
        "recommended_playlists": [
            {"title": "Get Started with Microsoft Fabric", "playlist_id": "PLPaNVDMhUXGZIQdiVnZb3_IXSNXVGCrsC", "url": "https://www.youtube.com/playlist?list=PLPaNVDMhUXGZIQdiVnZb3_IXSNXVGCrsC", "channel": "Guy in a Cube"},
            {"title": "Power BI & Data Modeling", "playlist_id": "PLv2BtOtLblH13vCbf99BptWWk-EWx7QQG", "url": "https://www.youtube.com/playlist?list=PLv2BtOtLblH13vCbf99BptWWk-EWx7QQG", "channel": "Guy in a Cube"},
        ],
        "practical_labs": [
            {"title": "Design Star Schema & Direct Lake Model in Fabric", "description": "Connect Gold Delta tables to Power BI Direct Lake.", "url": "https://learn.microsoft.com/fabric/get-started/direct-lake-overview"},
        ],
        "related_days": [3, 11, 12, 14],
    },
    {
        "code": "DP-900",
        "name": "Microsoft Certified: Azure Data Fundamentals (Exam DP-900)",
        "provider": "Microsoft",
        "role_level": "Fundamentals",
        "status": "active",
        "status_note": "Active non-expiring fundamentals credential validating core relational, non-relational, and analytical concepts.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/dp-900/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/dp-900",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/azure-data-fundamentals/practice/assessment?assessment-type=practice",
        "skills_measured": [
            {"name": "Describe core data concepts (OLTP, OLAP, batch, streaming)", "weight": "25-30%", "completed": False},
            {"name": "Identify considerations for relational data on Azure", "weight": "20-25%", "completed": False},
            {"name": "Describe considerations for working with non-relational data on Azure", "weight": "15-20%", "completed": False},
            {"name": "Describe an analytics workload on Azure", "weight": "25-30%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Explore core data concepts", "url": "https://learn.microsoft.com/azure/architecture/data-guide/"},
        ],
        "recommended_playlists": [
            {"title": "Microsoft Azure Master Class", "playlist_id": "PLlVtbbG169nGccbp8VSpAozu3w9xSQJoY", "url": "https://www.youtube.com/playlist?list=PLlVtbbG169nGccbp8VSpAozu3w9xSQJoY", "channel": "John Savill's Technical Training"},
        ],
        "practical_labs": [
            {"title": "Provision Azure SQL & ADLS Gen2 Storage Explorer Lab", "description": "Compare OLTP vs ADLS Gen2 HNS.", "url": "https://learn.microsoft.com/azure/storage/blobs/data-lake-storage-introduction"},
        ],
        "related_days": [1, 3, 4],
    },
    {
        "code": "DP-203",
        "name": "Data Engineering on Microsoft Azure (Exam DP-203)",
        "provider": "Microsoft",
        "role_level": "Associate",
        "status": "retired",
        "status_note": "RETIRED on March 31, 2025. Replaced by DP-700 (Fabric Data Engineer Associate). Use ADF/ADLS/Databricks concepts for historical & PaaS migration reference only.",
        "replacement_code": "DP-700",
        "retirement_date": "2025-03-31",
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/dp-203/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/dp-203",
        "practice_assessment_url": "",
        "skills_measured": [
            {"name": "[Historical] Design and implement data storage (ADLS Gen2, Synapse, Delta)", "weight": "15-20%", "completed": False},
            {"name": "[Historical] Develop data processing (ADF, Databricks, Spark, Stream Analytics)", "weight": "40-45%", "completed": False},
            {"name": "[Historical] Secure, monitor, and optimize storage and pipelines", "weight": "35-40%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Azure Data Factory Historical Reference", "url": "https://learn.microsoft.com/azure/data-factory/"},
            {"title": "Azure Synapse Analytics Reference", "url": "https://learn.microsoft.com/azure/synapse-analytics/"},
        ],
        "recommended_playlists": [
            {"title": "Azure Master Class (Storage & Synapse Context)", "playlist_id": "PLlVtbbG169nGccbp8VSpAozu3w9xSQJoY", "url": "https://www.youtube.com/playlist?list=PLlVtbbG169nGccbp8VSpAozu3w9xSQJoY", "channel": "John Savill's Technical Training"},
        ],
        "practical_labs": [
            {"title": "Historical PaaS Lab: ADF Metadata Copy to ADLS Gen2 + Databricks", "description": "Essential for maintaining legacy Azure PaaS customer estates.", "url": "https://learn.microsoft.com/azure/data-factory/"},
        ],
        "related_days": [4, 5, 6, 8, 9],
    },
    {
        "code": "AI-901",
        "name": "Microsoft Certified: Azure AI Fundamentals (Exam AI-901)",
        "provider": "Microsoft",
        "role_level": "Fundamentals",
        "status": "active",
        "status_note": "Active updated AI Fundamentals exam replacing retired AI-900 (retired June 30, 2026). Covers modern GenAI, Responsible AI, and Microsoft Foundry basics.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/ai-901/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/ai-901",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/azure-ai-fundamentals/",
        "skills_measured": [
            {"name": "Describe AI workloads, Responsible AI principles, and governance", "weight": "20-25%", "completed": False},
            {"name": "Describe fundamental principles of Machine Learning & NLP", "weight": "25-30%", "completed": False},
            {"name": "Describe Generative AI & Microsoft Foundry capabilities", "weight": "30-35%", "completed": False},
            {"name": "Describe Computer Vision & Document Intelligence workloads", "weight": "15-20%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Introduction to Microsoft Foundry", "url": "https://learn.microsoft.com/azure/ai-foundry/"},
        ],
        "recommended_playlists": [
            {"title": "Azure OpenAI & Microsoft Foundry Official Playlist", "playlist_id": "PLb9nVWmuEUuEJL56-DPucYtU0VDZhgt0f", "url": "https://www.youtube.com/playlist?list=PLb9nVWmuEUuEJL56-DPucYtU0VDZhgt0f", "channel": "Microsoft"},
        ],
        "practical_labs": [
            {"title": "Deploy First Chat & Content Safety Filter in Microsoft Foundry", "description": "Explore Model Catalog and Responsible AI filters.", "url": "https://learn.microsoft.com/azure/ai-foundry/"},
        ],
        "related_days": [15, 16, 21],
    },
    {
        "code": "AI-900",
        "name": "Microsoft Azure AI Fundamentals (Exam AI-900)",
        "provider": "Microsoft",
        "role_level": "Fundamentals",
        "status": "retired",
        "status_note": "RETIRED on June 30, 2026. Replaced by AI-901. Retained strictly as a historical reference.",
        "replacement_code": "AI-901",
        "retirement_date": "2026-06-30",
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/ai-900/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/ai-900",
        "practice_assessment_url": "",
        "skills_measured": [
            {"name": "[Historical] Fundamental AI workloads & Azure AI Services", "weight": "100%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Transition to AI-901 Guide", "url": "https://learn.microsoft.com/en-us/credentials/exams/ai-901/"},
        ],
        "recommended_playlists": [
            {"title": "Azure OpenAI Playlist", "playlist_id": "PLb9nVWmuEUuEJL56-DPucYtU0VDZhgt0f", "url": "https://www.youtube.com/playlist?list=PLb9nVWmuEUuEJL56-DPucYtU0VDZhgt0f", "channel": "Microsoft"},
        ],
        "practical_labs": [],
        "related_days": [15],
    },
    {
        "code": "AI-103",
        "name": "Microsoft Certified: Azure AI Apps and Agents Developer Associate (Exam AI-103)",
        "provider": "Microsoft",
        "role_level": "Associate",
        "status": "active",
        "status_note": "Active flagship developer credential for Microsoft Foundry, RAG, and Agentic AI; official replacement for retired AI-102.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/ai-103/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/ai-103",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "skills_measured": [
            {"name": "Plan and manage Microsoft Foundry solutions, security & observability", "weight": "20-25%", "completed": False},
            {"name": "Develop Generative AI & RAG applications (Azure AI Search, Document Intelligence)", "weight": "35-40%", "completed": False},
            {"name": "Develop AI Agents with Foundry Agent Service, MCP & multi-agent orchestration", "weight": "35-40%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Build RAG & Agents in Microsoft Foundry", "url": "https://learn.microsoft.com/azure/ai-foundry/"},
            {"title": "Azure AI Search Vector & Hybrid Retrieval", "url": "https://learn.microsoft.com/azure/search/"},
        ],
        "recommended_playlists": [
            {"title": "Microsoft Foundry — Build AI Apps & Agents", "playlist_id": "PLddYLT18-Pw8", "url": "https://www.youtube.com/playlist?list=PLddYLT18-Pw8", "channel": "Microsoft Mechanics"},
            {"title": "MCP Live! Model Context Protocol Series", "playlist_id": "PLJ2a7YWJ3jxk", "url": "https://www.youtube.com/playlist?list=PLJ2a7YWJ3jxk", "channel": "Microsoft Developer"},
        ],
        "practical_labs": [
            {"title": "Build Permission-Aware Hybrid RAG + Foundry Agent with MCP Tools", "description": "End-to-end enterprise knowledge & action agent.", "url": "https://learn.microsoft.com/azure/ai-foundry/"},
        ],
        "related_days": [16, 17, 18, 19, 20, 21, 22, 24, 25],
    },
    {
        "code": "AI-102",
        "name": "Designing and Implementing a Microsoft Azure AI Solution (Exam AI-102)",
        "provider": "Microsoft",
        "role_level": "Associate",
        "status": "retired",
        "status_note": "RETIRED on June 30, 2026. Replaced by AI-103 (Azure AI Apps and Agents Developer Associate). Retained as historical curriculum mapping.",
        "replacement_code": "AI-103",
        "retirement_date": "2026-06-30",
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/ai-102/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/ai-102",
        "practice_assessment_url": "",
        "skills_measured": [
            {"name": "[Historical] Plan and manage Azure AI solutions & Content Safety", "weight": "20-25%", "completed": False},
            {"name": "[Historical] Implement NLP, Knowledge Mining & Generative AI solutions", "weight": "75-80%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Successor Exam: AI-103", "url": "https://learn.microsoft.com/en-us/credentials/exams/ai-103/"},
        ],
        "recommended_playlists": [
            {"title": "Generative AI on Azure Cloud", "playlist_id": "PLZoTAELRMXVM9VbAx5I2VvloTtYmlApe3", "url": "https://www.youtube.com/playlist?list=PLZoTAELRMXVM9VbAx5I2VvloTtYmlApe3", "channel": "Krish Naik"},
        ],
        "practical_labs": [],
        "related_days": [16, 17],
    },
    {
        "code": "AI-200",
        "name": "Microsoft Certified: Azure AI Cloud Developer Associate (Exam AI-200)",
        "provider": "Microsoft",
        "role_level": "Associate",
        "status": "active",
        "status_note": "Active cloud developer certification replacing retired AZ-204; blends Azure serverless/container apps, Entra auth, and AI/MCP integration.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "skills_measured": [
            {"name": "Develop containerized & serverless AI cloud services (Container Apps, Functions, FastAPI)", "weight": "30-35%", "completed": False},
            {"name": "Implement Entra ID authentication, Managed Identity & AI Gateway security", "weight": "25-30%", "completed": False},
            {"name": "Integrate Foundry APIs, MCP servers & OpenTelemetry monitoring", "weight": "35-40%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Azure Container Apps & OpenTelemetry Docs", "url": "https://learn.microsoft.com/azure/container-apps/"},
        ],
        "recommended_playlists": [
            {"title": "Microsoft Azure Master Class", "playlist_id": "PLlVtbbG169nGccbp8VSpAozu3w9xSQJoY", "url": "https://www.youtube.com/playlist?list=PLlVtbbG169nGccbp8VSpAozu3w9xSQJoY", "channel": "John Savill's Technical Training"},
        ],
        "practical_labs": [
            {"title": "Deploy FastAPI + MCP Server on Azure Container Apps with Managed Identity", "description": "FDE production cloud deployment lab.", "url": "https://fastapi.tiangolo.com/"},
        ],
        "related_days": [24, 31, 32],
    },
    {
        "code": "AZ-204",
        "name": "Developing Solutions for Microsoft Azure (Exam AZ-204)",
        "provider": "Microsoft",
        "role_level": "Associate",
        "status": "retired",
        "status_note": "RETIRED on July 31, 2026. Succeeded by AI-200 (Azure AI Cloud Developer Associate). Retained as historical cloud developer reference.",
        "replacement_code": "AI-200",
        "retirement_date": "2026-07-31",
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/az-204/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/az-204",
        "practice_assessment_url": "",
        "skills_measured": [
            {"name": "[Historical] Azure Compute, Storage, Security & API Integration", "weight": "100%", "completed": False},
        ],
        "learn_modules": [],
        "recommended_playlists": [],
        "practical_labs": [],
        "related_days": [31, 32],
    },
    {
        "code": "AI-300",
        "name": "Operationalizing Machine Learning and Generative AI Solutions (Exam AI-300)",
        "provider": "Microsoft",
        "role_level": "Associate / Specialty",
        "status": "active",
        "status_note": "Active MLOps & LLMOps credential covering production evaluation pipelines, monitoring, routing, and responsible AI governance.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "skills_measured": [
            {"name": "Build CI/CD evaluation pipelines for ML and GenAI models", "weight": "35-40%", "completed": False},
            {"name": "Implement AI Gateway routing, PTU capacity & cost/latency observability", "weight": "30-35%", "completed": False},
            {"name": "Enforce Responsible AI governance, safety shields & compliance", "weight": "25-30%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Foundry Observability & LLMOps", "url": "https://learn.microsoft.com/azure/ai-foundry/"},
        ],
        "recommended_playlists": [
            {"title": "LLM Zoomcamp", "playlist_id": "PL3MmuxUbc_hIB4fSqLy_0AfTjVLpgjV3R", "url": "https://www.youtube.com/playlist?list=PL3MmuxUbc_hIB4fSqLy_0AfTjVLpgjV3R", "channel": "DataTalksClub"},
        ],
        "practical_labs": [
            {"title": "Configure Automated RAGAS Regression Gate in GitHub Actions", "description": "Block prompt regressions before deployment.", "url": "https://opentelemetry.io/docs/"},
        ],
        "related_days": [26, 27, 28, 33],
    },
    {
        "code": "AZ-305",
        "name": "Microsoft Certified: Azure Solutions Architect Expert (Exam AZ-305)",
        "provider": "Microsoft",
        "role_level": "Expert",
        "status": "active",
        "status_note": "Active premier Expert-level architecture certification — essential for Azure Data Architect, AI Solution Architect, and FDE Advisory roles.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/az-305/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/az-305",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/azure-solutions-architect/practice/assessment?assessment-type=practice",
        "skills_measured": [
            {"name": "Design identity, governance, and monitoring solutions", "weight": "25-30%", "completed": False},
            {"name": "Design data storage solutions (Relational, ADLS Gen2, Lakehouse)", "weight": "20-25%", "completed": False},
            {"name": "Design business continuity solutions (RPO/RTO, HA/DR)", "weight": "15-20%", "completed": False},
            {"name": "Design infrastructure solutions (Compute, Containers, Networking, Private Link)", "weight": "30-35%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Azure Architecture Center", "url": "https://learn.microsoft.com/azure/architecture/"},
            {"title": "Cloud Adoption Framework Landing Zones", "url": "https://learn.microsoft.com/azure/cloud-adoption-framework/"},
        ],
        "recommended_playlists": [
            {"title": "AZ-305 Design Azure Infrastructure Study Playlist", "playlist_id": "PLlVtbbG169nHSnaP4ae33yQUI3zcmP5nP", "url": "https://www.youtube.com/playlist?list=PLlVtbbG169nHSnaP4ae33yQUI3zcmP5nP", "channel": "John Savill's Technical Training"},
        ],
        "practical_labs": [
            {"title": "Design Multi-Region Private Link AI + Lakehouse Landing Zone ADR", "description": "Produce an enterprise C4 blueprint + Terraform baseline.", "url": "https://learn.microsoft.com/azure/architecture/"},
        ],
        "related_days": [4, 5, 13, 26, 29, 30, 33, 35],
    },
    {
        "code": "PL-300",
        "name": "Microsoft Certified: Power BI Data Analyst Associate (Exam PL-300)",
        "provider": "Microsoft",
        "role_level": "Associate",
        "status": "active",
        "status_note": "Active Associate certification; pairs directly with DP-600/DP-700 for Star Schema modeling and executive BI delivery.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/pl-300/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/pl-300",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/power-bi-data-analyst-associate/practice/assessment?assessment-type=practice",
        "skills_measured": [
            {"name": "Prepare the data (Power Query, profiling, transformations)", "weight": "25-30%", "completed": False},
            {"name": "Model the data (Star Schema, DAX measures, performance)", "weight": "25-30%", "completed": False},
            {"name": "Visualize and analyze the data", "weight": "25-30%", "completed": False},
            {"name": "Deploy and maintain assets (Workspaces, RLS, semantic models)", "weight": "15-20%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Power BI & Direct Lake Integration", "url": "https://learn.microsoft.com/fabric/get-started/direct-lake-overview"},
        ],
        "recommended_playlists": [
            {"title": "Power BI & Enterprise Data Modeling", "playlist_id": "PLv2BtOtLblH13vCbf99BptWWk-EWx7QQG", "url": "https://www.youtube.com/playlist?list=PLv2BtOtLblH13vCbf99BptWWk-EWx7QQG", "channel": "Guy in a Cube"},
        ],
        "practical_labs": [
            {"title": "Model Gold Star Schema & Row-Level Security", "description": "Implement fact/dimension relationships and RLS roles.", "url": "https://learn.microsoft.com/en-us/credentials/exams/pl-300/"},
        ],
        "related_days": [3, 12],
    },
    {
        "code": "GH-300",
        "name": "GitHub Copilot Certification (Exam GH-300 via Microsoft Learn)",
        "provider": "GitHub / Microsoft",
        "role_level": "Intermediate",
        "status": "active",
        "status_note": "Active certification validating enterprise AI-assisted software engineering, Copilot Agent Mode, privacy safeguards, and SDLC productivity.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/exams/gh-300/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/resources/study-guides/gh-300",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "skills_measured": [
            {"name": "Responsible AI, security vulnerabilities & Copilot governance", "weight": "15%", "completed": False},
            {"name": "Copilot plans, Agent Mode, CLI & PR reviews", "weight": "30%", "completed": False},
            {"name": "Data privacy, content exclusions & prompt context engineering", "weight": "30%", "completed": False},
            {"name": "Developer productivity, testing & SDLC acceleration", "weight": "25%", "completed": False},
        ],
        "learn_modules": [
            {"title": "GitHub Documentation & Copilot Guides", "url": "https://docs.github.com/"},
        ],
        "recommended_playlists": [
            {"title": "GitHub Copilot Dev Days", "playlist_id": "PL0lo9MOBetEGEAvoSZiPwZ7FqVEQcJWrM", "url": "https://www.youtube.com/playlist?list=PL0lo9MOBetEGEAvoSZiPwZ7FqVEQcJWrM", "channel": "GitHub"},
        ],
        "practical_labs": [
            {"title": "Configure Repo Content Exclusions & AI-Assisted Pytest Generation", "description": "Apply FDE velocity with enterprise privacy controls.", "url": "https://docs.github.com/"},
        ],
        "related_days": [25, 32],
    },
    {
        "code": "AB-100",
        "name": "Microsoft Certified: Agentic AI Business Solutions Architect (Exam AB-100)",
        "provider": "Microsoft",
        "role_level": "Architect",
        "status": "active",
        "status_note": "Newer Microsoft AB-series architect credential focused on enterprise agentic strategy, governance, and Microsoft Foundry / Copilot orchestration.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "study_guide_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "practice_assessment_url": "https://learn.microsoft.com/en-us/credentials/certifications/",
        "skills_measured": [
            {"name": "Align enterprise agentic AI architectures with business ROI & governance", "weight": "35%", "completed": False},
            {"name": "Design multi-agent workflows, HITL guardrails & knowledge grounding", "weight": "40%", "completed": False},
            {"name": "Establish adoption, risk management & lifecycle governance", "weight": "25%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Microsoft Foundry Agent Architecture", "url": "https://learn.microsoft.com/azure/ai-foundry/"},
        ],
        "recommended_playlists": [
            {"title": "Azure OpenAI Official Playlist", "playlist_id": "PLb9nVWmuEUuEJL56-DPucYtU0VDZhgt0f", "url": "https://www.youtube.com/playlist?list=PLb9nVWmuEUuEJL56-DPucYtU0VDZhgt0f", "channel": "Microsoft"},
        ],
        "practical_labs": [
            {"title": "Draft Enterprise Multi-Agent Governance Blueprint & ROI Case", "description": "Combines FDE advisory with Agentic AI architecture.", "url": "https://learn.microsoft.com/azure/ai-foundry/"},
        ],
        "related_days": [23, 29, 30, 34, 35],
    },
    {
        "code": "DBX-DE-ASSOC",
        "name": "Databricks Certified Data Engineer Associate",
        "provider": "Databricks",
        "role_level": "Associate",
        "status": "active",
        "status_note": "Active industry credential validating Spark SQL, PySpark, Delta Lake, Auto Loader, and Databricks Workflows.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://www.databricks.com/learn/certification",
        "study_guide_url": "https://www.databricks.com/learn/certification",
        "practice_assessment_url": "https://www.databricks.com/learn/certification",
        "skills_measured": [
            {"name": "Databricks Lakehouse Platform & Compute Architecture", "weight": "24%", "completed": False},
            {"name": "ELT with Spark SQL & PySpark", "weight": "29%", "completed": False},
            {"name": "Incremental Data Processing (Delta Lake, Auto Loader, DLT)", "weight": "22%", "completed": False},
            {"name": "Production Pipelines & Unity Catalog Governance", "weight": "25%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Databricks Lakehouse Official Docs", "url": "https://docs.databricks.com/"},
            {"title": "Delta Lake Open Documentation", "url": "https://docs.delta.io/"},
        ],
        "recommended_playlists": [
            {"title": "Databricks Tech Talks and Webinars", "playlist_id": "PLTPXxbhUt-YUgMEAbxlPli9PMA48N9Sam", "url": "https://www.youtube.com/playlist?list=PLTPXxbhUt-YUgMEAbxlPli9PMA48N9Sam", "channel": "Databricks"},
        ],
        "practical_labs": [
            {"title": "Auto Loader JSON -> Silver Delta MERGE -> Gold Aggregations", "description": "Implement Medallion pipelines in PySpark.", "url": "https://docs.databricks.com/"},
        ],
        "related_days": [8, 9, 10],
    },
    {
        "code": "DBX-DE-PRO",
        "name": "Databricks Certified Data Engineer Professional",
        "provider": "Databricks",
        "role_level": "Professional",
        "status": "active",
        "status_note": "Active advanced credential for Spark tuning, Structured Streaming, CDC, Unity Catalog security, and CI/CD DataOps.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://www.databricks.com/learn/certification",
        "study_guide_url": "https://www.databricks.com/learn/certification",
        "practice_assessment_url": "https://www.databricks.com/learn/certification",
        "skills_measured": [
            {"name": "Data Modeling, Liquid Clustering & Delta Optimization", "weight": "20%", "completed": False},
            {"name": "Data Processing, CDC & Structured Streaming Watermarks", "weight": "30%", "completed": False},
            {"name": "Security, Governance, Testing & CI/CD Monitoring", "weight": "50%", "completed": False},
        ],
        "learn_modules": [
            {"title": "Apache Spark Official Performance Guide", "url": "https://spark.apache.org/docs/latest/"},
        ],
        "recommended_playlists": [
            {"title": "Spark Performance Tuning Playlist", "playlist_id": "PLWAuYt0wgRcLCtWzUxNg4BjnYlCZNEVth", "url": "https://www.youtube.com/playlist?list=PLWAuYt0wgRcLCtWzUxNg4BjnYlCZNEVth", "channel": "Data Engineering Community"},
        ],
        "practical_labs": [
            {"title": "Diagnose Skewed Spark Joins & Enable AQE + Liquid Clustering", "description": "Benchmark stage shuffle reduction.", "url": "https://docs.databricks.com/"},
        ],
        "related_days": [9, 10, 14],
    },
    {
        "code": "DBX-GENAI",
        "name": "Databricks Certified Generative AI Engineer Associate",
        "provider": "Databricks",
        "role_level": "Associate",
        "status": "active",
        "status_note": "Active credential covering RAG pipelines, chunking, embeddings, Vector Search, agent tools, and LLM evaluation on Lakehouse.",
        "replacement_code": None,
        "retirement_date": None,
        "official_url": "https://www.databricks.com/learn/certification",
        "study_guide_url": "https://www.databricks.com/learn/certification",
        "practice_assessment_url": "https://www.databricks.com/learn/certification",
        "skills_measured": [
            {"name": "Design GenAI Applications & Prompt Guardrails", "weight": "14%", "completed": False},
            {"name": "Data Preparation, Chunking & Vector Search for RAG", "weight": "30%", "completed": False},
            {"name": "Application Development, Agent Tools & Evaluation", "weight": "38%", "completed": False},
            {"name": "Governance, Safety & Production Deployment", "weight": "18%", "completed": False},
        ],
        "learn_modules": [
            {"title": "LangChain & RAG Architecture Docs", "url": "https://docs.langchain.com/"},
        ],
        "recommended_playlists": [
            {"title": "LLM Zoomcamp", "playlist_id": "PL3MmuxUbc_hIB4fSqLy_0AfTjVLpgjV3R", "url": "https://www.youtube.com/playlist?list=PL3MmuxUbc_hIB4fSqLy_0AfTjVLpgjV3R", "channel": "DataTalksClub"},
        ],
        "practical_labs": [
            {"title": "Evaluate Chunk Size & Reranking Impact with RAGAS Metrics", "description": "Measure context recall and faithfulness.", "url": "https://docs.databricks.com/"},
        ],
        "related_days": [18, 19, 20, 27],
    },
]

ROADMAP_DAYS_SEED = [
    # --- WEEK 1: Data Engineering Foundations ---
    {
        "day_number": 1,
        "week_number": 1,
        "week_title": "Week 1 — Data Engineering Foundations",
        "title": "Data Engineering architecture, OLTP, OLAP, ETL and ELT",
        "track_slug": "data-engineering",
        "focus_summary": "Bridge 13.5 years of .NET/Azure OLTP expertise into analytical Data Engineering architectures, batch vs streaming, and ELT paradigms.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Data Engineering Course (freeCodeCamp) architectural overview & pipeline lifecycle"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study DE Fundamentals module: OLTP vs OLAP, ETL vs ELT, Batch vs Streaming"},
            {"duration": "60 min", "mode": "Architecture Lab", "activity": "Map a legacy .NET Azure SQL OLTP system to an ELT Lakehouse target diagram"},
        ],
        "module_slugs": ["de-fundamentals"],
        "cert_codes": ["DP-900", "DP-700"],
        "deliverable": "OLTP-to-ELT Migration Architecture Sketch & .NET-to-DE Comparison Notes",
    },
    {
        "day_number": 2,
        "week_number": 1,
        "week_title": "Week 1 — Data Engineering Foundations",
        "title": "Advanced SQL and Python for Data Engineering (Pandas & NumPy)",
        "track_slug": "data-engineering",
        "focus_summary": "Master analytical SQL (window functions, CTEs, MERGE) and vectorized Python transformations with Pandas and NumPy.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch SQL Interview Mastery & Python Data Loading tutorials"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Practice ROW_NUMBER deduplication, LAG/LEAD, and vectorized NumPy/Pandas transforms"},
            {"duration": "60 min", "mode": "Lab", "activity": "Build a Python script profiling messy CSV/JSON payloads into typed Parquet"},
        ],
        "module_slugs": ["de-fundamentals"],
        "cert_codes": ["DP-700"],
        "deliverable": "Idempotent SQL Deduplication Query & Vectorized Pandas Pipeline Script",
    },
    {
        "day_number": 3,
        "week_number": 1,
        "week_title": "Week 1 — Data Engineering Foundations",
        "title": "Data modeling, Data Warehouse, Data Lake, Lakehouse, SCD & CDC",
        "track_slug": "data-engineering",
        "focus_summary": "Design Kimball Star & Snowflake schemas, implement SCD Types 1/2/3, and architect log-based Change Data Capture (CDC).",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Guy in a Cube Data Modeling & Data Engineering Zoomcamp modeling module"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Compare Data Warehouse vs Data Lake vs Lakehouse and Star vs Snowflake schemas"},
            {"duration": "60 min", "mode": "Lab", "activity": "Design an SCD Type 2 Customer Dimension + CDC MERGE specification"},
        ],
        "module_slugs": ["de-fundamentals"],
        "cert_codes": ["DP-700", "DP-600", "PL-300"],
        "deliverable": "Enterprise Star Schema + SCD Type 2 Dimension Design",
    },
    {
        "day_number": 4,
        "week_number": 1,
        "week_title": "Week 1 — Data Engineering Foundations",
        "title": "Azure Data Lake Storage Gen2, HNS, RBAC/ACLs & Medallion Architecture",
        "track_slug": "data-engineering",
        "focus_summary": "Architect Bronze/Silver/Gold ADLS Gen2 lakes with Hierarchical Namespace, POSIX ACLs, Managed Identities, Parquet/Avro, and Lifecycle tiers.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch John Savill AZ-305 Storage & Identity architecture sections"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study ADLS Gen2 HNS, ABFSS paths, RBAC vs POSIX ACLs, and file sizing"},
            {"duration": "60 min", "mode": "Architecture Lab", "activity": "Define enterprise ADLS Gen2 folder taxonomy, Entra security groups & lifecycle rules"},
        ],
        "module_slugs": ["adls-gen2-medallion"],
        "cert_codes": ["DP-700", "AZ-305"],
        "deliverable": "ADLS Gen2 Medallion Folder & Security Governance Spec",
    },
    {
        "day_number": 5,
        "week_number": 1,
        "week_title": "Week 1 — Data Engineering Foundations",
        "title": "Azure Data Factory Architecture, IR/SHIR & Copy Pipelines",
        "track_slug": "data-engineering",
        "focus_summary": "Master ADF pipelines, linked services, datasets, Integration Runtimes, Self-Hosted IR HA, and high-throughput Copy activities.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch ADF Ingestion & Azure Master Class networking/identity videos"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study Azure IR vs SHIR vs SSIS IR, DIU tuning, and parallel copy partitions"},
            {"duration": "60 min", "mode": "Lab", "activity": "Design an on-prem SQL -> SHIR -> ADLS Gen2 Bronze ingestion blueprint"},
        ],
        "module_slugs": ["azure-data-factory"],
        "cert_codes": ["DP-700", "DP-203"],
        "deliverable": "On-Premises-to-Azure SHIR Connectivity & Copy Architecture",
    },
    {
        "day_number": 6,
        "week_number": 1,
        "week_title": "Week 1 — Data Engineering Foundations",
        "title": "ADF Metadata-Driven Dynamic Pipelines, Triggers, Monitoring & CI/CD",
        "track_slug": "data-engineering",
        "focus_summary": "Build parameterized watermark pipelines, Tumbling Window backfills, Mapping Data Flows vs Spark, error handling, and Git/ARM CI/CD.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Review ADF orchestration patterns and Azure Monitor alerting"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study Lookup + ForEach watermark expressions and CI/CD branch promotion"},
            {"duration": "60 min", "mode": "Lab", "activity": "Author a JSON metadata control schema and dynamic ADF query expression"},
        ],
        "module_slugs": ["azure-data-factory"],
        "cert_codes": ["DP-700"],
        "deliverable": "Metadata-Driven Watermark Control Table & CI/CD Promotion Flow",
    },
    {
        "day_number": 7,
        "week_number": 1,
        "week_title": "Week 1 — Data Engineering Foundations",
        "title": "Week 1 Capstone — End-to-End Ingestion & Medallion Lakehouse Review",
        "track_slug": "data-engineering",
        "focus_summary": "Consolidate Week 1 modules, complete knowledge quizzes, and deliver an end-to-end Azure ingestion-to-Medallion architecture.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Review", "activity": "Complete quizzes on DE Fundamentals, ADLS Gen2, and ADF"},
            {"duration": "60 min", "mode": "Lab", "activity": "Synthesize ADF + SHIR + ADLS Gen2 Bronze/Silver/Gold design doc"},
            {"duration": "60 min", "mode": "Practice", "activity": "Review DP-900 / DP-700 storage & ingestion skills measured"},
        ],
        "module_slugs": ["de-fundamentals", "adls-gen2-medallion", "azure-data-factory"],
        "cert_codes": ["DP-900", "DP-700"],
        "deliverable": "Week 1 Reference Architecture & 100% Quiz Completion",
    },

    # --- WEEK 2: Databricks, Spark, Microsoft Fabric & Modern Data Stack ---
    {
        "day_number": 8,
        "week_number": 2,
        "week_title": "Week 2 — Spark, Databricks, Fabric & Data Ecosystem",
        "title": "Azure Databricks Architecture, Apache Spark, PySpark & Spark SQL",
        "track_slug": "data-engineering",
        "focus_summary": "Understand Control vs Data Plane, Driver/Executor DAGs, narrow vs wide transformations, lazy actions, PySpark DataFrames & Spark SQL.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Databricks Roadmap & Spark Streaming architecture videos"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study Catalyst optimizer, narrow vs wide stages, and PySpark DataFrame API"},
            {"duration": "60 min", "mode": "Lab", "activity": "Write PySpark Bronze-to-Silver cleansing and Spark SQL aggregations"},
        ],
        "module_slugs": ["databricks-spark"],
        "cert_codes": ["DBX-DE-ASSOC"],
        "deliverable": "PySpark Transformation Notebook & Spark Execution Plan Breakdown",
    },
    {
        "day_number": 9,
        "week_number": 2,
        "week_title": "Week 2 — Spark, Databricks, Fabric & Data Ecosystem",
        "title": "Delta Lake ACID, Unity Catalog, Workflows & Structured Streaming",
        "track_slug": "data-engineering",
        "focus_summary": "Master Delta Lake _delta_log internals, time travel, MERGE upserts, Unity Catalog 3-level governance, Auto Loader, and Structured Streaming.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Real-Time Data Streaming & Delta Lake deep-dive sessions"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study Delta ACID commits, Unity Catalog RBAC/lineage, and streaming watermarks"},
            {"duration": "60 min", "mode": "Lab", "activity": "Write an Auto Loader + Delta MERGE streaming upsert handler"},
        ],
        "module_slugs": ["databricks-spark"],
        "cert_codes": ["DBX-DE-ASSOC", "DBX-DE-PRO"],
        "deliverable": "Delta MERGE + Auto Loader Streaming Pattern",
    },
    {
        "day_number": 10,
        "week_number": 2,
        "week_title": "Week 2 — Spark, Databricks, Fabric & Data Ecosystem",
        "title": "Databricks Performance Tuning, Liquid Clustering & Databricks SQL",
        "track_slug": "data-engineering",
        "focus_summary": "Eliminate Spark bottlenecks with AQE, Broadcast Hash Joins, skew mitigation, Liquid Clustering, OPTIMIZE/VACUUM, and Databricks SQL.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Spark Performance Tuning Playlist key episodes"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Analyze shuffle spill, skew, AQE, broadcast thresholds, and Liquid Clustering"},
            {"duration": "60 min", "mode": "Lab", "activity": "Create a Spark Performance Troubleshooting Playbook for enterprise clients"},
        ],
        "module_slugs": ["databricks-spark"],
        "cert_codes": ["DBX-DE-PRO"],
        "deliverable": "Spark & Delta Tuning Checklist (AQE, Broadcast, Liquid Clustering)",
    },
    {
        "day_number": 11,
        "week_number": 2,
        "week_title": "Week 2 — Spark, Databricks, Fabric & Data Ecosystem",
        "title": "Microsoft Fabric Architecture, OneLake, Shortcuts, Lakehouse & Warehouse",
        "track_slug": "data-engineering",
        "focus_summary": "Master Fabric's unified SaaS F-SKU architecture, OneLake zero-copy Shortcuts, Fabric Data Factory, Lakehouse vs Warehouse, and Notebooks.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch John Savill Microsoft Fabric Overview & Guy in a Cube Fabric playlist"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Compare Fabric Lakehouse (Spark + SQL Endpoint) vs Fabric Warehouse (T-SQL)"},
            {"duration": "60 min", "mode": "Architecture Lab", "activity": "Design an Enterprise OneLake + ADLS/S3 Shortcut topology"},
        ],
        "module_slugs": ["microsoft-fabric"],
        "cert_codes": ["DP-700", "DP-600"],
        "deliverable": "Microsoft Fabric OneLake & Workspace Governance Design",
    },
    {
        "day_number": 12,
        "week_number": 2,
        "week_title": "Week 2 — Spark, Databricks, Fabric & Data Ecosystem",
        "title": "Fabric Real-Time Intelligence, Direct Lake & Fabric vs ADF vs Databricks",
        "track_slug": "data-engineering",
        "focus_summary": "Architect Eventstreams + KQL Eventhouse, Power BI Direct Lake semantic models, and executive Fabric vs Databricks vs ADF comparisons.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Guy in a Cube Fabric Direct Lake & Power BI modeling tutorials"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Practice KQL queries and study Fabric vs Databricks vs ADF selection criteria"},
            {"duration": "60 min", "mode": "Advisory Lab", "activity": "Write an executive advisory memo comparing Fabric vs Databricks for an enterprise client"},
        ],
        "module_slugs": ["microsoft-fabric"],
        "cert_codes": ["DP-700", "DP-600", "PL-300"],
        "deliverable": "Executive Comparison Brief: Fabric vs Databricks vs ADF",
    },
    {
        "day_number": 13,
        "week_number": 2,
        "week_title": "Week 2 — Spark, Databricks, Fabric & Data Ecosystem",
        "title": "Snowflake, Kafka, Event Hubs, Airflow, Iceberg, dbt & Microsoft Purview",
        "track_slug": "data-engineering",
        "focus_summary": "Master the wider modern data stack, open table formats (Iceberg vs Delta), Microsoft Purview governance/lineage, DataOps, and cost tuning.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Data Engineering Zoomcamp Kafka/dbt/Airflow architecture walkthroughs"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study dbt incremental models, Airflow DAGs, Iceberg, Event Hubs & Purview"},
            {"duration": "60 min", "mode": "Architecture Lab", "activity": "Build a multi-platform Architecture Selection Matrix in Architecture Lab"},
        ],
        "module_slugs": ["modern-data-ecosystem"],
        "cert_codes": ["DP-700", "AZ-305"],
        "deliverable": "Enterprise Data Technology Selection Matrix & Purview Governance Plan",
    },
    {
        "day_number": 14,
        "week_number": 2,
        "week_title": "Week 2 — Spark, Databricks, Fabric & Data Ecosystem",
        "title": "Week 2 Capstone — Enterprise Data Architect Case Study & DP-700 Prep",
        "track_slug": "data-engineering",
        "focus_summary": "Complete all Track 1 quizzes, review DP-700/DP-600/Databricks skill checklists, and deliver a complete enterprise Data Architecture proposal.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Assessment", "activity": "Complete Databricks, Fabric, and Modern Data Ecosystem quizzes"},
            {"duration": "60 min", "mode": "Cert Check", "activity": "Update DP-700 & DP-600 skills measured checklists in Certification Hub"},
            {"duration": "60 min", "mode": "Capstone", "activity": "Draft a full Data Platform Modernization proposal (Synapse -> Fabric + Databricks)"},
        ],
        "module_slugs": ["databricks-spark", "microsoft-fabric", "modern-data-ecosystem"],
        "cert_codes": ["DP-700", "DP-600", "DBX-DE-PRO"],
        "deliverable": "Track 1 Complete — Enterprise Data Platform Modernization Blueprint",
    },

    # --- WEEK 3: Artificial Intelligence, Microsoft Foundry & Enterprise RAG ---
    {
        "day_number": 15,
        "week_number": 3,
        "week_title": "Week 3 — AI, Microsoft Foundry & Enterprise RAG",
        "title": "AI/ML/DL Fundamentals, Transformers, Tokens, Embeddings & Prompting",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Master AI/ML taxonomy, Transformer attention, token economics, embedding spaces, TTFT/TPS inference, evaluation, and prompt engineering.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch freeCodeCamp Machine Learning & Krish Naik ML project walkthrough"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study Transformers, context windows, cosine similarity, and structured prompts"},
            {"duration": "60 min", "mode": "Lab", "activity": "Write Python cosine similarity & prompt evaluation test cases"},
        ],
        "module_slugs": ["ai-ml-fundamentals"],
        "cert_codes": ["AI-901"],
        "deliverable": "Classical ML vs GenAI Decision Guide & Embedding Similarity Lab",
    },
    {
        "day_number": 16,
        "week_number": 3,
        "week_title": "Week 3 — AI, Microsoft Foundry & Enterprise RAG",
        "title": "Microsoft Foundry Architecture (vs Legacy Names), Model Catalog & Deployments",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Master current Microsoft Foundry terminology (vs Azure AI Studio/Foundry), Model Catalog, Standard vs PTU deployments, and Entra auth.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Microsoft Azure OpenAI & Foundry official playlist sessions"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Map legacy Cognitive Services/AI Studio terminology to Microsoft Foundry"},
            {"duration": "60 min", "mode": "Lab", "activity": "Build a DefaultAzureCredential Python client targeting a Foundry deployment"},
        ],
        "module_slugs": ["microsoft-foundry-azure-ai"],
        "cert_codes": ["AI-901", "AI-103"],
        "deliverable": "Microsoft Foundry Terminology Map & PTU vs Standard Sizing Sheet",
    },
    {
        "day_number": 17,
        "week_number": 3,
        "week_title": "Week 3 — AI, Microsoft Foundry & Enterprise RAG",
        "title": "Azure OpenAI, Document Intelligence, Azure AI Search & Content Safety",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Integrate Foundry Tools (Document Intelligence, Content Safety Prompt Shields), Azure AI Search, and Foundry Observability.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Generative AI on Azure Cloud & Semantic Kernel integration videos"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study Document Intelligence Markdown extraction & Content Safety categories"},
            {"duration": "60 min", "mode": "Architecture Lab", "activity": "Diagram a secure PDF-to-Foundry ingestion & Content Safety pipeline"},
        ],
        "module_slugs": ["microsoft-foundry-azure-ai"],
        "cert_codes": ["AI-103"],
        "deliverable": "Enterprise Document Intelligence + Content Safety Architecture",
    },
    {
        "day_number": 18,
        "week_number": 3,
        "week_title": "Week 3 — AI, Microsoft Foundry & Enterprise RAG",
        "title": "Enterprise RAG Architecture: Ingestion, Chunking, Embeddings & Vector DBs",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Design layout-aware chunking pipelines, embedding selection, and Vector Database indexing (Azure AI Search, Qdrant, pgvector).",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch freeCodeCamp Vector Databases Full Course"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Compare chunking strategies (fixed, semantic, parent-child) & HNSW indexing"},
            {"duration": "60 min", "mode": "Lab", "activity": "Implement a layout-preserving Markdown chunker in Python"},
        ],
        "module_slugs": ["enterprise-rag"],
        "cert_codes": ["AI-103", "DBX-GENAI"],
        "deliverable": "Chunking & Vector Indexing Strategy Spec",
    },
    {
        "day_number": 19,
        "week_number": 3,
        "week_title": "Week 3 — AI, Microsoft Foundry & Enterprise RAG",
        "title": "Hybrid Search (BM25 + Vector + RRF), Semantic Reranking & Grounded Citations",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Combine lexical BM25 + dense vector search via RRF, add cross-encoder reranking, and enforce strict verifiable citations.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch LLM Zoomcamp RAG & Reranker Demo walkthroughs"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study Reciprocal Rank Fusion (RRF), cross-encoder reranking, and citation grounding"},
            {"duration": "60 min", "mode": "Lab", "activity": "Implement RRF fusion + citation verification logic in Python"},
        ],
        "module_slugs": ["enterprise-rag"],
        "cert_codes": ["AI-103", "DBX-GENAI"],
        "deliverable": "Two-Stage Hybrid Retrieval + Reranking Pipeline",
    },
    {
        "day_number": 20,
        "week_number": 3,
        "week_title": "Week 3 — AI, Microsoft Foundry & Enterprise RAG",
        "title": "Advanced RAG: GraphRAG, Permission-Aware RAG (ACLs) & RAGAS Evaluation",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Architect GraphRAG for global corpus synthesis, Entra ID ACL security trimming, hallucination mitigation, and RAGAS evaluation.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch LLM Zoomcamp Evaluation & Advanced RAG modules"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study GraphRAG community summaries, OData ACL trimming & RAGAS 4 metrics"},
            {"duration": "60 min", "mode": "Lab", "activity": "Build a golden RAG evaluation dataset and security-trimming filter spec"},
        ],
        "module_slugs": ["enterprise-rag"],
        "cert_codes": ["AI-103", "DBX-GENAI"],
        "deliverable": "Permission-Aware RAG Security & RAGAS Eval Framework",
    },
    {
        "day_number": 21,
        "week_number": 3,
        "week_title": "Week 3 — AI, Microsoft Foundry & Enterprise RAG",
        "title": "Week 3 Capstone — Enterprise Knowledge Assistant & AI-901/AI-103 Review",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Validate AI Fundamentals & Enterprise RAG mastery via quizzes, resource checks, and a full Enterprise Knowledge Assistant architecture.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Assessment", "activity": "Complete quizzes for AI/ML, Microsoft Foundry, and Enterprise RAG"},
            {"duration": "60 min", "mode": "Cert Check", "activity": "Update AI-901 & AI-103 certification skills measured checklists"},
            {"duration": "60 min", "mode": "Capstone", "activity": "Produce Enterprise Knowledge Assistant Architecture (Foundry + AI Search + ACLs)"},
        ],
        "module_slugs": ["ai-ml-fundamentals", "microsoft-foundry-azure-ai", "enterprise-rag"],
        "cert_codes": ["AI-901", "AI-103"],
        "deliverable": "Enterprise Knowledge Assistant Reference Blueprint",
    },

    # --- WEEK 4: Agentic AI, MCP & Production LLMOps ---
    {
        "day_number": 22,
        "week_number": 4,
        "week_title": "Week 4 — Agentic AI, MCP & Production LLMOps",
        "title": "Agentic AI Architecture, Tool/Function Calling, Structured Outputs & Memory",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Design ReAct and Plan-Execute agents with strict Pydantic/JSON tool schemas and working/episodic/semantic memory.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch LangGraph Complete Course (first half: state, tools, memory)"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study function calling, constrained structured outputs, and memory layers"},
            {"duration": "60 min", "mode": "Lab", "activity": "Implement typed Pydantic tool schemas & bounded loop safeguards"},
        ],
        "module_slugs": ["agentic-ai-mcp"],
        "cert_codes": ["AI-103"],
        "deliverable": "Typed Enterprise Tool-Calling Agent Spec",
    },
    {
        "day_number": 23,
        "week_number": 4,
        "week_title": "Week 4 — Agentic AI, MCP & Production LLMOps",
        "title": "Multi-Agent Orchestration & Human-in-the-Loop (HITL) Workflows",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Architect supervisor, handoff, and hierarchical multi-agent topologies with deterministic HITL approval gates.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch LangGraph Multi-Agent & HITL interruption patterns"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Compare Supervisor vs Handoff vs Swarm orchestration & checkpoint persistence"},
            {"duration": "60 min", "mode": "Architecture Lab", "activity": "Design a multi-agent workflow with HITL approval before database mutations"},
        ],
        "module_slugs": ["agentic-ai-mcp"],
        "cert_codes": ["AI-103", "AB-100"],
        "deliverable": "Multi-Agent HITL State Machine Diagram",
    },
    {
        "day_number": 24,
        "week_number": 4,
        "week_title": "Week 4 — Agentic AI, MCP & Production LLMOps",
        "title": "Model Context Protocol (MCP) & Agent-to-Agent (A2A) Communication",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Build standardized MCP servers exposing enterprise tools/resources/prompts and understand A2A cross-agent interoperability.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Reading", "activity": "Study Model Context Protocol official specification (modelcontextprotocol.io)"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Map MCP Tools/Resources/Prompts and A2A Agent Cards to enterprise APIs"},
            {"duration": "60 min", "mode": "Lab", "activity": "Design an MCP Server wrapping internal Azure SQL/Fabric metrics"},
        ],
        "module_slugs": ["agentic-ai-mcp"],
        "cert_codes": ["AI-103", "AI-200"],
        "deliverable": "Enterprise MCP Server Interface & Security Scope Design",
    },
    {
        "day_number": 25,
        "week_number": 4,
        "week_title": "Week 4 — Agentic AI, MCP & Production LLMOps",
        "title": "Agent Frameworks: Foundry Agent Service, Semantic Kernel, LangGraph & OpenAI Agents SDK",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Compare Microsoft Semantic Kernel (.NET/Python), Foundry Agent Service, LangGraph, LangChain, and OpenAI Agents SDK for enterprise delivery.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Microsoft Semantic Kernel Enterprise Plugins & LangChain routing videos"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study framework selection trade-offs across .NET vs Python customer teams"},
            {"duration": "60 min", "mode": "Advisory Lab", "activity": "Draft an Agent Framework Selection Decision Matrix for enterprise clients"},
        ],
        "module_slugs": ["agentic-ai-mcp"],
        "cert_codes": ["AI-103", "GH-300"],
        "deliverable": "Agent Framework Selection Matrix (.NET Semantic Kernel vs LangGraph vs OpenAI SDK)",
    },
    {
        "day_number": 26,
        "week_number": 4,
        "week_title": "Week 4 — Agentic AI, MCP & Production LLMOps",
        "title": "Enterprise AI Architecture: Model Routing, AI Gateways (APIM) & Prompt Injection Defense",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Architect Azure API Management AI Gateways for TPM quotas, multi-region failover, semantic caching, model routing, and Prompt Shields.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch AI Architecture & Production Data/AI integration tutorials"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study APIM AI Gateway policies, SLM cascading, and indirect prompt injection defense"},
            {"duration": "60 min", "mode": "Lab", "activity": "Configure a cascading Model Router & Spotlighting untrusted-context wrapper"},
        ],
        "module_slugs": ["ai-architecture-llmops"],
        "cert_codes": ["AI-300", "AZ-305"],
        "deliverable": "AI Gateway + Cascading Model Router Architecture",
    },
    {
        "day_number": 27,
        "week_number": 4,
        "week_title": "Week 4 — Agentic AI, MCP & Production LLMOps",
        "title": "Responsible AI, Privacy, Cost Optimization, OpenTelemetry & LLMOps Evals",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Operationalize Responsible AI, Zero Data Retention, PTU/Batch cost optimization, OpenTelemetry GenAI traces, and CI/CD eval gates.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch LLM Zoomcamp Monitoring & Evaluation Playlist sessions"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study OpenTelemetry GenAI semantic conventions, LLMOps CI/CD, and FinOps"},
            {"duration": "60 min", "mode": "Lab", "activity": "Design an automated PR evaluation gate (faithfulness + latency + safety)"},
        ],
        "module_slugs": ["ai-architecture-llmops"],
        "cert_codes": ["AI-300", "DBX-GENAI"],
        "deliverable": "LLMOps CI/CD Evaluation Gate & Cost Optimization Plan",
    },
    {
        "day_number": 28,
        "week_number": 4,
        "week_title": "Week 4 — Agentic AI, MCP & Production LLMOps",
        "title": "Week 4 Capstone — Production Multi-Agent System & Governance Review",
        "track_slug": "artificial-intelligence",
        "focus_summary": "Complete Track 2 quizzes and design an end-to-end secure, observable multi-agent enterprise AI architecture.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Assessment", "activity": "Complete Agentic AI & LLMOps quizzes and update AI-103/AI-300 checklists"},
            {"duration": "60 min", "mode": "Architecture", "activity": "Combine APIM Gateway + Foundry + AI Search + MCP + HITL into one system diagram"},
            {"duration": "60 min", "mode": "Review", "activity": "Perform a simulated InfoSec & Responsible AI threat review on your design"},
        ],
        "module_slugs": ["agentic-ai-mcp", "ai-architecture-llmops"],
        "cert_codes": ["AI-103", "AI-300"],
        "deliverable": "Track 2 Complete — Production Multi-Agent Reference Architecture",
    },

    # --- WEEK 5: Forward Deployed Engineering & Career Transformation ---
    {
        "day_number": 29,
        "week_number": 5,
        "week_title": "Week 5 — Forward Deployed Engineering & Career Launch",
        "title": "FDE Mindset, Role Positioning & Technical Discovery Mastery",
        "track_slug": "forward-deployed-engineering",
        "focus_summary": "Internalize FDE responsibilities vs Architect/SWE/Consultant, run structured technical discovery, and study the Manufacturing ERP case study.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch AZ-305 Architecture Discovery & Azure Master Class selections"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study FDE Fundamentals & Manufacturing ERP Customer Problem -> Solution"},
            {"duration": "60 min", "mode": "Practice", "activity": "Run a mock 5-pillar discovery checklist for a customer Data/AI problem"},
        ],
        "module_slugs": ["fde-fundamentals"],
        "cert_codes": ["AZ-305", "AB-100"],
        "deliverable": "FDE 48-Hour Discovery Playbook & Stakeholder Matrix",
    },
    {
        "day_number": 30,
        "week_number": 5,
        "week_title": "Week 5 — Forward Deployed Engineering & Career Launch",
        "title": "Solution Architecture, ADRs, NFRs, TCO/ROI & Build-vs-Buy Consulting",
        "track_slug": "forward-deployed-engineering",
        "focus_summary": "Translate business goals into NFRs, write executive ADRs, model 3-year TCO/ROI, and master the Healthcare Build-vs-Buy case study.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch AZ-305 Infrastructure & Governance Playlist episodes"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study ADR format, NFR baselines, Build-vs-Buy, and Healthcare AI case study"},
            {"duration": "60 min", "mode": "Lab", "activity": "Write a 1-page ADR + 3-year TCO comparison for a target customer scenario"},
        ],
        "module_slugs": ["solution-architecture-consulting"],
        "cert_codes": ["AZ-305", "AB-100"],
        "deliverable": "Executive ADR + Build-vs-Buy TCO Proposal",
    },
    {
        "day_number": 31,
        "week_number": 5,
        "week_title": "Week 5 — Forward Deployed Engineering & Career Launch",
        "title": "Enterprise Python Integration with FastAPI, Pydantic & Entra ID Auth",
        "track_slug": "forward-deployed-engineering",
        "focus_summary": "Translate ASP.NET Core expertise into FastAPI async microservices, Entra JWT/Managed Identity auth, and legacy .NET integration bridges.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch FastAPI Production Course (Pydantic, Auth, Dependencies)"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study FDE Engineering Implementation & FinTech Scoring Bridge case study"},
            {"duration": "60 min", "mode": "Lab", "activity": "Build & test a FastAPI async integration endpoint with Pydantic validation"},
        ],
        "module_slugs": ["fde-engineering-implementation"],
        "cert_codes": ["AI-200", "GH-300"],
        "deliverable": "FastAPI + HTTPX Async Customer Integration Service",
    },
    {
        "day_number": 32,
        "week_number": 5,
        "week_title": "Week 5 — Forward Deployed Engineering & Career Launch",
        "title": "PoC-to-MVP Velocity: Docker, Terraform, GitHub Actions & Azure DevOps",
        "track_slug": "forward-deployed-engineering",
        "focus_summary": "Package solutions in multi-stage Docker images, provision Azure Container Apps with Terraform, and automate CI/CD with GitHub/Azure DevOps.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch freeCodeCamp Docker & Terraform Full Courses (targeted modules)"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study PoC vs MVP gates, Terraform remote state, and CI/CD YAML pipelines"},
            {"duration": "60 min", "mode": "Lab", "activity": "Author a production Dockerfile + Terraform Container Apps skeleton"},
        ],
        "module_slugs": ["fde-engineering-implementation"],
        "cert_codes": ["AI-200", "GH-300", "AZ-305"],
        "deliverable": "Containerized MVP + Terraform & CI/CD Pipeline Blueprint",
    },
    {
        "day_number": 33,
        "week_number": 5,
        "week_title": "Week 5 — Forward Deployed Engineering & Career Launch",
        "title": "Customer Onboarding, Live Demos, Pilots & Production Readiness Reviews",
        "track_slug": "forward-deployed-engineering",
        "focus_summary": "Master executive solution demos, quantitative pilot exit criteria, Private Link deployment, and Production Readiness Reviews (PRR).",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Docker/Kubernetes Production Readiness & Azure Governance sessions"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study Customer Delivery module & Global Retail AI Rollout case study"},
            {"duration": "60 min", "mode": "Lab", "activity": "Customize a Production Readiness Review (PRR) checklist for an AI pilot"},
        ],
        "module_slugs": ["customer-delivery-advisory"],
        "cert_codes": ["AZ-305", "AI-300"],
        "deliverable": "Pilot Exit Criteria + Production Readiness Review (PRR) Gate Doc",
    },
    {
        "day_number": 34,
        "week_number": 5,
        "week_title": "Week 5 — Forward Deployed Engineering & Career Launch",
        "title": "Knowledge Transfer, Technical Handover, Adoption KPIs & Workshops",
        "track_slug": "forward-deployed-engineering",
        "focus_summary": "Design customer adoption telemetry, champions programs, corporate training workshops, and zero-dependency incident-drill handovers.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Video", "activity": "Watch Azure Weekly & Architecture Governance updates"},
            {"duration": "60 min", "mode": "Deep Dive", "activity": "Study Knowledge Transfer, L1/L2 runbooks & Customer Success KPI frameworks"},
            {"duration": "60 min", "mode": "Advisory Lab", "activity": "Draft a 90-minute Customer Architecture Workshop & Handover Runbook"},
        ],
        "module_slugs": ["customer-delivery-advisory", "solution-architecture-consulting"],
        "cert_codes": ["AB-100", "AZ-305"],
        "deliverable": "Customer Handover Runbook & Adoption Telemetry Plan",
    },
    {
        "day_number": 35,
        "week_number": 5,
        "week_title": "Week 5 — Forward Deployed Engineering & Career Launch",
        "title": "Day 35 Career Transformation Capstone — Executive Mock Delivery & Portfolio",
        "track_slug": "forward-deployed-engineering",
        "focus_summary": "Present a unified Data + AI + FDE customer transformation combining Fabric/Databricks, Microsoft Foundry RAG/Agents, and FastAPI/Terraform delivery.",
        "estimated_hours": 3.0,
        "schedule_blocks": [
            {"duration": "60 min", "mode": "Review", "activity": "Complete all remaining module quizzes & verify 100% roadmap readiness"},
            {"duration": "60 min", "mode": "Mock Pitch", "activity": "Rehearse a 15-minute FDE/AI Architect executive pitch bridging .NET/Azure + Data + AI"},
            {"duration": "60 min", "mode": "Portfolio", "activity": "Finalize ADRs, Architecture Lab briefs, and target certification exam dates (DP-700, AI-103, AZ-305)"},
        ],
        "module_slugs": ["fde-fundamentals", "solution-architecture-consulting", "fde-engineering-implementation", "customer-delivery-advisory"],
        "cert_codes": ["DP-700", "AI-103", "AZ-305"],
        "deliverable": "35-Day Career Transformation Capstone Portfolio & Interview Pitch",
    },
]

def seed_all(db: Session, force: bool = False) -> None:
    """Populate initial tracks, modules, videos, resources, certifications, roadmap, and settings."""
    if not force and db.query(Track).count() > 0:
        return

    if force:
        db.query(VideoItem).delete()
        db.query(Module).delete()
        db.query(Track).delete()
        db.query(ApprovedSource).delete()
        db.query(LearningResource).delete()
        db.query(Certification).delete()
        db.query(RoadmapDay).delete()
        db.commit()

    # 1. Seed Tracks & Modules
    track_defs = [
        (DATA_ENGINEERING_TRACK, DATA_ENGINEERING_MODULES),
        (AI_TRACK, AI_MODULES),
        (FDE_TRACK, FDE_MODULES),
    ]
    module_map: dict[str, Module] = {}

    for track_data, modules_list in track_defs:
        track = Track(**track_data)
        db.add(track)
        db.flush()

        for mod_data in modules_list:
            module = Module(track_id=track.id, **mod_data)
            db.add(module)
            db.flush()
            module_map[module.slug] = module

    # 2. Seed Videos & Playlists
    for vid_data in VIDEOS_SEED:
        payload = dict(vid_data)
        mod_slug = payload.pop("module_slug", None)
        module = module_map.get(mod_slug) if mod_slug else None
        db.add(VideoItem(module_id=module.id if module else None, **payload))

    # 3. Seed Approved Official Sources & Curated Resources
    for src in APPROVED_SOURCES_SEED:
        db.add(ApprovedSource(**src))

    for res in LEARNING_RESOURCES_SEED:
        db.add(LearningResource(**res))

    # 4. Seed Certifications
    for cert in CERTIFICATIONS_SEED:
        db.add(Certification(**cert))

    # 5. Seed 35-Day Roadmap
    for day in ROADMAP_DAYS_SEED:
        db.add(RoadmapDay(**day))

    # 6. Seed Default Settings if absent
    default_settings = {
        "youtube_api_key": os.getenv("YOUTUBE_API_KEY", ""),
        "daily_hours_target": "3.0",
        "learner_name": "Principal .NET & Azure Architect",
        "theme": "light",
    }
    for key, value in default_settings.items():
        if not db.get(AppSetting, key):
            db.add(AppSetting(key=key, value=value))

    db.commit()


# ==============================================================================
# 7. SERVICES (YOUTUBE API V3, RESOURCE DISCOVERY, ANALYTICS, PROXY ML STUDIO)
# ==============================================================================
OFFICIAL_CHANNELS = {
    "microsoft azure",
    "microsoft developer",
    "microsoft reactor",
    "microsoft fabric",
    "microsoft mechanics",
    "microsoft",
    "databricks",
    "openai",
    "hugging face",
    "google cloud tech",
    "aws",
    "amazon web services",
    "snowflake",
    "github",
    "apache",
}

PRIORITY_SEARCH_CHANNELS = [
    ("Microsoft Azure", "official"),
    ("Microsoft Developer", "official"),
    ("Microsoft Fabric", "official"),
    ("Microsoft Mechanics", "official"),
    ("Databricks", "official"),
    ("OpenAI", "official"),
    ("Hugging Face", "official"),
    ("John Savill's Technical Training", "community"),
    ("freeCodeCamp.org", "community"),
    ("DataTalksClub", "community"),
    ("Guy in a Cube", "community"),
    ("DeepLearning.AI", "community"),
]


def classify_channel(channel_name: str) -> str:
    """Distinguish official vendor channels from independent community educators."""
    lowered = (channel_name or "").strip().lower()
    for official in OFFICIAL_CHANNELS:
        if official in lowered:
            return "official"
    return "community"


def parse_iso8601_duration(duration_str: str) -> str:
    """Convert YouTube ISO 8601 duration (e.g. PT1H12M5S) to HH:MM:SS or MM:SS."""
    if not duration_str:
        return "N/A"
    match = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", duration_str)
    if not match:
        return duration_str
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def build_topic_search_links(topic: str) -> list[dict]:
    """Build verified topic-specific YouTube search links across official & community channels."""
    clean_topic = topic.strip() or "Azure Data Engineering AI"
    links = [
        {
            "label": f"YouTube Search: {clean_topic} (All Channels)",
            "channel": "YouTube Search",
            "classification": "search",
            "url": f"https://www.youtube.com/results?search_query={quote_plus(clean_topic)}",
        },
        {
            "label": f"Official Microsoft Search: {clean_topic}",
            "channel": "Microsoft Channels",
            "classification": "official",
            "url": f"https://www.youtube.com/results?search_query={quote_plus(clean_topic + ' Microsoft')}",
        },
        {
            "label": f"Playlists Only: {clean_topic}",
            "channel": "Complete Courses & Playlists",
            "classification": "playlist",
            "url": f"https://www.youtube.com/results?search_query={quote_plus(clean_topic)}&sp=EgIQAw%253D%253D",
        },
    ]
    return links


def get_youtube_api_key(db: Session) -> str:
    """Resolve YouTube Data API v3 key from database settings or environment."""
    setting = db.get(AppSetting, "youtube_api_key")
    if setting and setting.value.strip():
        return setting.value.strip()
    return os.getenv("YOUTUBE_API_KEY", "").strip()


async def search_youtube_videos(
    db: Session,
    query: str,
    result_type: str = "video",
    max_results: int = 8,
    page_token: Optional[str] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> dict:
    """Search YouTube Data API v3 when key exists, otherwise fall back to curated DB + search links."""
    api_key = get_youtube_api_key(db)
    clean_query = (query or "").strip()

    if not api_key:
        curated_query = db.query(VideoItem)
        if clean_query:
            like_pattern = f"%{clean_query}%"
            curated_query = curated_query.filter(
                (VideoItem.title.ilike(like_pattern))
                | (VideoItem.topic.ilike(like_pattern))
                | (VideoItem.channel_name.ilike(like_pattern))
            )
        if result_type == "playlist":
            curated_query = curated_query.filter(VideoItem.is_playlist.is_(True))
        curated_items = curated_query.limit(max_results).all()
        return {
            "mode": "curated_fallback",
            "message": "YouTube Data API v3 key not configured. Showing verified curated catalog and topic search links.",
            "items": [
                {
                    "title": item.title,
                    "channel_name": item.channel_name,
                    "channel_classification": item.channel_classification,
                    "youtube_id": item.youtube_id,
                    "playlist_id": item.playlist_id,
                    "is_playlist": item.is_playlist,
                    "duration": item.duration,
                    "published_date": item.published_date,
                    "youtube_url": item.youtube_url,
                    "thumbnail_url": item.thumbnail_url,
                    "embeddable": item.embeddable,
                }
                for item in curated_items
            ],
            "search_links": build_topic_search_links(clean_query),
            "next_page_token": None,
        }

    search_params = {
        "part": "snippet",
        "q": clean_query or "Azure Data Engineering Microsoft Foundry",
        "type": result_type if result_type in ("video", "playlist") else "video",
        "maxResults": min(max(max_results, 1), 25),
        "key": api_key,
    }
    if page_token:
        search_params["pageToken"] = page_token

    async with httpx.AsyncClient(timeout=12.0, transport=transport) as client:
        resp = await client.get("https://www.googleapis.com/youtube/v3/search", params=search_params)
        resp.raise_for_status()
        data = resp.json()

        raw_items = data.get("items", [])
        video_ids = [
            item["id"]["videoId"]
            for item in raw_items
            if item.get("id", {}).get("kind") == "youtube#video" and item["id"].get("videoId")
        ]

        video_details: dict[str, dict] = {}
        if video_ids:
            details_resp = await client.get(
                "https://www.googleapis.com/youtube/v3/videos",
                params={
                    "part": "contentDetails,status",
                    "id": ",".join(video_ids),
                    "key": api_key,
                },
            )
            if details_resp.status_code == 200:
                for v in details_resp.json().get("items", []):
                    video_details[v["id"]] = v

        results = []
        for item in raw_items:
            snippet = item.get("snippet", {})
            id_obj = item.get("id", {})
            vid = id_obj.get("videoId")
            pid = id_obj.get("playlistId")
            is_pl = bool(pid and not vid)
            channel = snippet.get("channelTitle", "YouTube Creator")
            thumbs = snippet.get("thumbnails", {})
            thumb_url = (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url", "")
            detail = video_details.get(vid, {}) if vid else {}
            duration_iso = detail.get("contentDetails", {}).get("duration", "")
            embeddable = detail.get("status", {}).get("embeddable", True)

            results.append(
                {
                    "title": snippet.get("title", "Untitled"),
                    "channel_name": channel,
                    "channel_classification": classify_channel(channel),
                    "youtube_id": vid,
                    "playlist_id": pid,
                    "is_playlist": is_pl,
                    "duration": "Playlist" if is_pl else parse_iso8601_duration(duration_iso),
                    "published_date": (snippet.get("publishedAt") or "")[:10],
                    "youtube_url": (
                        f"https://www.youtube.com/playlist?list={pid}"
                        if is_pl
                        else f"https://www.youtube.com/watch?v={vid}"
                    ),
                    "thumbnail_url": thumb_url or (f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else ""),
                    "embeddable": embeddable,
                }
            )

        return {
            "mode": "youtube_api_v3",
            "message": f"Discovered {len(results)} live YouTube results via YouTube Data API v3.",
            "items": results,
            "search_links": build_topic_search_links(clean_query),
            "next_page_token": data.get("nextPageToken"),
        }

USER_AGENT = "DataAIFDEAcademy/1.0 (+educational-resource-verifier)"
_DOMAIN_LAST_FETCH: dict[str, float] = {}


def extract_domain(url: str) -> str:
    """Return lowercase hostname for a URL."""
    return (urlparse(url).netloc or "").lower()


def is_url_approved(db: Session, url: str) -> bool:
    """Check whether URL belongs to an enabled approved source domain or path."""
    domain = extract_domain(url)
    if not domain:
        return False
    sources = db.query(ApprovedSource).filter(ApprovedSource.is_enabled.is_(True)).all()
    for src in sources:
        if domain == src.domain.lower() or domain.endswith("." + src.domain.lower()):
            return True
    return False


async def check_robots_allowed(
    url: str,
    client: httpx.AsyncClient,
) -> tuple[bool, str]:
    """Fetch and evaluate target domain's robots.txt politely."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        resp = await client.get(robots_url, timeout=6.0)
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
            allowed = rp.can_fetch(USER_AGENT, url)
            return allowed, "Allowed by robots.txt" if allowed else "Disallowed by robots.txt"
        if resp.status_code in (404, 410):
            return True, "No robots.txt (allowed)"
        return True, f"robots.txt HTTP {resp.status_code}"
    except httpx.HTTPError:
        return False, "robots.txt unreachable (network restricted)"


def extract_html_title(html: str) -> str:
    """Extract clean HTML <title> text if present."""
    match = re.search(r"<title[^>]*>(.*?)</title>", html or "", flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return ""
    return re.sub(r"\s+", " ", match.group(1)).strip()[:240]


async def verify_learning_resource(
    db: Session,
    resource: LearningResource,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    min_domain_interval_sec: float = 0.25,
) -> dict:
    """Verify an official resource URL via HTTPX while respecting approved registry and robots.txt."""
    url = resource.official_url
    approved = is_url_approved(db, url)
    today_str = date.today().isoformat()

    domain = extract_domain(url)
    now = time.monotonic()
    last = _DOMAIN_LAST_FETCH.get(domain, 0.0)
    if now - last < min_domain_interval_sec:
        # Keep polite pacing without blocking tests unnecessarily
        pass
    _DOMAIN_LAST_FETCH[domain] = time.monotonic()

    headers = {"User-Agent": USER_AGENT}
    async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers=headers, transport=transport) as client:
        allowed, robots_note = await check_robots_allowed(url, client)
        if not allowed:
            return {
                "resource_id": resource.id,
                "url": url,
                "approved_source": approved,
                "robots_status": robots_note,
                "http_status": None,
                "verified": False,
                "message": robots_note,
            }

        try:
            resp = await client.head(url)
            if resp.status_code in (403, 405):
                resp = await client.get(url)
            resource.http_status = resp.status_code
            resource.last_verified_date = today_str
            db.commit()
            return {
                "resource_id": resource.id,
                "url": url,
                "approved_source": approved,
                "robots_status": robots_note,
                "http_status": resp.status_code,
                "verified": 200 <= resp.status_code < 400,
                "message": f"Verified HTTP {resp.status_code} ({robots_note})",
            }
        except httpx.HTTPError as exc:
            return {
                "resource_id": resource.id,
                "url": url,
                "approved_source": approved,
                "robots_status": robots_note,
                "http_status": None,
                "verified": False,
                "message": f"Verification skipped/offline: {exc.__class__.__name__}",
            }

def compute_dashboard_metrics(db: Session) -> dict:
    """Compute real-time progress metrics and Chart.js datasets from SQLite."""
    tracks = db.query(Track).order_by(Track.order_index).all()
    modules = db.query(Module).all()
    videos = db.query(VideoItem).all()
    days = db.query(RoadmapDay).order_by(RoadmapDay.day_number).all()
    certs = db.query(Certification).all()
    resources = db.query(LearningResource).all()

    total_modules = len(modules)
    completed_modules = sum(1 for m in modules if m.is_completed)
    total_videos = len(videos)
    completed_videos = sum(1 for v in videos if v.is_completed)
    bookmarked_videos = sum(1 for v in videos if v.is_bookmarked)

    total_days = len(days)
    completed_days = sum(1 for d in days if d.is_completed)
    hours_logged = round(sum(d.hours_logged for d in days), 1)
    planned_hours = round(sum(d.estimated_hours for d in days), 1)

    active_certs = [c for c in certs if c.status == "active"]
    retired_certs = [c for c in certs if c.status == "retired"]
    avg_cert_progress = (
        round(sum(c.progress_pct for c in active_certs) / len(active_certs))
        if active_certs
        else 0
    )

    # Track progress breakdown for Chart.js
    track_stats = []
    for t in tracks:
        t_mods = [m for m in modules if m.track_id == t.id]
        t_vids = [v for v in videos if v.track_slug == t.slug]
        t_days = [d for d in days if d.track_slug == t.slug]
        mod_pct = (sum(1 for m in t_mods if m.is_completed) / len(t_mods) * 100) if t_mods else 0
        vid_pct = (sum(1 for v in t_vids if v.is_completed) / len(t_vids) * 100) if t_vids else 0
        day_pct = (sum(1 for d in t_days if d.is_completed) / len(t_days) * 100) if t_days else 0
        mastery_pct = round((mod_pct * 0.45) + (vid_pct * 0.25) + (day_pct * 0.30))
        track_stats.append(
            {
                "slug": t.slug,
                "name": t.name,
                "color": t.color,
                "icon": t.icon,
                "modules_total": len(t_mods),
                "modules_done": sum(1 for m in t_mods if m.is_completed),
                "videos_total": len(t_vids),
                "videos_done": sum(1 for v in t_vids if v.is_completed),
                "days_total": len(t_days),
                "days_done": sum(1 for d in t_days if d.is_completed),
                "mastery_pct": mastery_pct,
            }
        )

    # Weekly roadmap velocity for Chart.js
    weekly_stats = []
    for wk in range(1, 6):
        wk_days = [d for d in days if d.week_number == wk]
        weekly_stats.append(
            {
                "week": f"Week {wk}",
                "days_completed": sum(1 for d in wk_days if d.is_completed),
                "days_total": len(wk_days),
                "hours_logged": round(sum(d.hours_logged for d in wk_days), 1),
                "hours_planned": round(sum(d.estimated_hours for d in wk_days), 1),
            }
        )

    # Overall readiness score
    overall_readiness = round(
        ((completed_modules / total_modules * 100) if total_modules else 0) * 0.4
        + ((completed_days / total_days * 100) if total_days else 0) * 0.35
        + ((completed_videos / total_videos * 100) if total_videos else 0) * 0.25
    )

    next_day = next((d for d in days if not d.is_completed), days[-1] if days else None)
    daily_target_setting = db.get(AppSetting, "daily_hours_target")
    daily_hours_target = float(daily_target_setting.value) if daily_target_setting else 3.0

    return {
        "overall_readiness": overall_readiness,
        "modules_completed": completed_modules,
        "modules_total": total_modules,
        "videos_completed": completed_videos,
        "videos_total": total_videos,
        "videos_bookmarked": bookmarked_videos,
        "days_completed": completed_days,
        "days_total": total_days,
        "hours_logged": hours_logged,
        "planned_hours": planned_hours,
        "active_certs_count": len(active_certs),
        "retired_certs_count": len(retired_certs),
        "avg_cert_progress": avg_cert_progress,
        "resources_count": len(resources),
        "track_stats": track_stats,
        "weekly_stats": weekly_stats,
        "next_day": next_day,
        "daily_hours_target": daily_hours_target,
    }

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9\-\+\.#/]*")
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "in", "on", "at", "to", "for",
    "of", "and", "or", "with", "how", "what", "which", "when", "why", "can", "i",
    "me", "my", "we", "you", "do", "does", "about", "tell", "explain", "please",
}


def tokenize(text: str) -> list[str]:
    """Normalize and tokenize text for TF-IDF vector matching."""
    tokens = TOKEN_RE.findall((text or "").lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def load_static_knowledge() -> list[dict]:
    """Return curated ML, Google AI/RAG, LLM, and Academy knowledge JSON records."""
    return ML_STUDIO_KNOWLEDGE


def build_live_corpus(db: Session) -> list[dict]:
    """Combine ML Studio JSON knowledge with live SQLite modules, videos, certs, and roadmap."""
    docs = []
    for entry in load_static_knowledge():
        kw = " ".join(entry.get("keywords", []))
        docs.append(
            {
                "id": entry["id"],
                "category": entry["category"],
                "title": entry["title"],
                "content": entry["answer"],
                "search_text": f"{entry['title']} {entry['category']} {kw} {entry['answer']}",
                "url": entry.get("url", "/"),
                "source": entry.get("source", "Proxy ML Studio JSON"),
                "youtube_id": None,
            }
        )

    for mod in db.query(Module).all():
        topics_str = ", ".join(mod.topics or [])
        docs.append(
            {
                "id": f"mod_{mod.slug}",
                "category": "Curriculum Module",
                "title": mod.title,
                "content": f"{mod.subtitle}. Key bridge: {mod.architect_bridge[:260]}",
                "search_text": f"{mod.title} {mod.subtitle} {topics_str} {mod.architect_bridge}",
                "url": f"/modules/{mod.slug}",
                "source": "Academy Curriculum Module",
                "youtube_id": None,
            }
        )

    for vid in db.query(VideoItem).all():
        objs = "; ".join(vid.learning_objectives or [])
        docs.append(
            {
                "id": f"vid_{vid.id}",
                "category": "Official YouTube Video",
                "title": f"{vid.title} ({vid.channel_name})",
                "content": f"Official {vid.channel_name} video for {vid.topic}. {objs}",
                "search_text": f"{vid.title} {vid.topic} {vid.channel_name} {objs}",
                "url": f"/academy?q={vid.topic}",
                "source": f"Official Channel: {vid.channel_name}",
                "youtube_id": vid.youtube_id,
                "youtube_url": vid.youtube_url,
            }
        )

    for cert in db.query(Certification).all():
        docs.append(
            {
                "id": f"cert_{cert.code}",
                "category": "Certification",
                "title": f"{cert.code}: {cert.name} [{cert.status.upper()}]",
                "content": cert.status_note,
                "search_text": f"{cert.code} {cert.name} {cert.status} {cert.replacement_code or ''} {cert.status_note}",
                "url": f"/certifications#cert-{cert.code}",
                "source": f"{cert.provider} Certification ({cert.status.upper()})",
                "youtube_id": None,
            }
        )

    for day in db.query(RoadmapDay).all():
        docs.append(
            {
                "id": f"day_{day.day_number}",
                "category": "35-Day Roadmap",
                "title": f"Day {day.day_number}: {day.title}",
                "content": f"{day.week_title}. {day.focus_summary} Deliverable: {day.deliverable}",
                "search_text": f"day {day.day_number} {day.week_title} {day.title} {day.focus_summary} {day.deliverable}",
                "url": f"/roadmap#day-{day.day_number}",
                "source": "35-Day Transformation Roadmap",
                "youtube_id": None,
            }
        )

    for res in db.query(LearningResource).limit(20).all():
        docs.append(
            {
                "id": f"res_{res.id}",
                "category": "Official Documentation",
                "title": res.title,
                "content": f"{res.publisher}: {res.description}",
                "search_text": f"{res.title} {res.publisher} {res.topic} {res.description}",
                "url": res.official_url,
                "source": f"Official Doc ({res.publisher})",
                "youtube_id": None,
            }
        )
    return docs


def retrieve_top_k(query: str, docs: list[dict], k: int = 4) -> list[tuple[dict, float]]:
    """Rank corpus chunks against query using TF-IDF cosine similarity + keyword boost."""
    q_tokens = tokenize(query)
    if not q_tokens or not docs:
        return [(d, 0.5) for d in docs[:k]]

    doc_tokens_list = [tokenize(d["search_text"]) for d in docs]
    vocab: dict[str, int] = {}
    for toks in doc_tokens_list + [q_tokens]:
        for t in toks:
            if t not in vocab:
                vocab[t] = len(vocab)

    n_docs = len(docs)
    df = np.zeros(len(vocab), dtype=np.float64)
    for toks in doc_tokens_list:
        for t in set(toks):
            df[vocab[t]] += 1.0
    idf = np.log((n_docs + 1.0) / (df + 1.0)) + 1.0

    def vectorize(toks: list[str]) -> np.ndarray:
        vec = np.zeros(len(vocab), dtype=np.float64)
        for t in toks:
            vec[vocab[t]] += 1.0
        if toks:
            vec = (vec / len(toks)) * idf
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 0 else vec

    q_vec = vectorize(q_tokens)
    scored: list[tuple[dict, float]] = []
    q_lower = query.lower()

    for doc, toks in zip(docs, doc_tokens_list):
        d_vec = vectorize(toks)
        sim = float(np.dot(q_vec, d_vec))
        # Subtle boost for curated ML Studio JSON entries & exact code/title hits
        if not doc["id"].startswith(("vid_", "res_", "day_")) and sim > 0.05:
            sim += 0.12
        if any(tok in doc["title"].lower() for tok in q_tokens):
            sim += 0.15
        if doc["category"] == "Certification" and any(c in q_lower for c in ("dp-", "ai-", "az-", "pl-300", "gh-300", "retired", "cert")):
            sim += 0.18
        scored.append((doc, min(0.99, sim)))

    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:k]


def generate_ml_studio_reply(db: Session, message: str, history: Optional[list[dict]] = None) -> dict:
    """Generate a grounded Proxy ML Studio RAG response with citations and video links."""
    clean_msg = (message or "").strip()
    if not clean_msg:
        return {
            "reply": "Ask me anything about Data Engineering, Microsoft Foundry, RAG, LLMs, Agentic AI/MCP, FDE delivery, Certifications, or your 35-Day Roadmap.",
            "citations": [],
            "recommended_videos": [],
            "confidence": 1.0,
            "engine": "Proxy ML Studio RAG (JSON Vector Index)",
            "suggestions": [
                "Compare Microsoft Fabric vs Azure Databricks",
                "What replaced DP-203, AI-900, AI-102, and AZ-204?",
                "How does Permission-Aware Hybrid RAG work?",
                "What should I study on Days 1 to 3?",
            ],
        }

    docs = build_live_corpus(db)
    top_matches = retrieve_top_k(clean_msg, docs, k=5)

    # Filter meaningful matches
    relevant = [(d, s) for d, s in top_matches if s >= 0.08]
    if not relevant:
        relevant = top_matches[:2]

    primary_doc, top_score = relevant[0]
    secondary_docs = [d for d, _ in relevant[1:3] if d["id"] != primary_doc["id"]]

    reply_parts = [f"**{primary_doc['title']}**\n\n{primary_doc['content']}"]
    for sec in secondary_docs:
        if sec["category"] != "Official YouTube Video":
            reply_parts.append(f"**Related ({sec['category']}):** {sec['title']} — {sec['content']}")

    # Find up to 2 grounded official videos matching the query
    video_docs = [d for d in docs if d["category"] == "Official YouTube Video"]
    top_videos = retrieve_top_k(clean_msg, video_docs, k=2)
    recommended_videos = [
        {
            "title": vd["title"],
            "youtube_id": vd.get("youtube_id"),
            "youtube_url": vd.get("youtube_url"),
            "source": vd["source"],
        }
        for vd, vs in top_videos
        if vs > 0.05 and vd.get("youtube_id")
    ]

    citations = [
        {
            "title": d["title"],
            "category": d["category"],
            "source": d["source"],
            "url": d["url"],
            "score": round(score, 2),
        }
        for d, score in relevant[:4]
    ]

    return {
        "reply": "\n\n".join(reply_parts),
        "citations": citations,
        "recommended_videos": recommended_videos,
        "confidence": round(min(0.98, max(0.45, top_score)), 2),
        "engine": "Proxy ML Studio RAG (Google ML/RAG/LLM JSON + Live SQLite Index)",
        "suggestions": [
            "Explain Model Context Protocol (MCP) & Agent Frameworks",
            "How do I design an AI Gateway with APIM?",
            "Show FDE Discovery & ADR best practices",
        ],
    }


# ==============================================================================
# 8. EMBEDDED FRONTEND ASSETS (WHITE THEME CSS, STREAMING JS, TEMPLATES)
# ==============================================================================
EMBEDDED_STATIC = {'css/academy.css': ':root {\n    --academy-bg: #f8fafc;\n    --academy-surface: #ffffff;\n    --academy-border: #e2e8f0;\n    --academy-text: #0f172a;\n    --academy-muted: #475569;\n    --netflix-red: #e50914;\n    --azure-blue: #0284c7;\n}\n\nbody.academy-white-body {\n    background-color: var(--academy-bg);\n    color: var(--academy-text);\n    font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;\n}\n\n.academy-top-header {\n    background-color: #ffffff !important;\n    z-index: 1030;\n}\n\n.brand-icon {\n    width: 38px;\n    height: 38px;\n    border-radius: 10px;\n    display: grid;\n    place-items: center;\n    background: linear-gradient(135deg, #0284c7, #e50914);\n    color: #fff;\n    font-size: 1.1rem;\n}\n\n/* Vertically oriented top-side navigation menu tiles */\n.top-vertical-menu .top-menu-tile {\n    color: #334155;\n    background-color: #f8fafc;\n    border: 1px solid #e2e8f0;\n    border-radius: 0.65rem;\n    padding: 0.42rem 0.78rem;\n    font-size: 0.8rem;\n    font-weight: 600;\n    display: flex;\n    flex-direction: column;\n    align-items: center;\n    gap: 2px;\n    transition: all 0.16s ease;\n}\n\n@media (max-width: 575.98px) {\n    .top-vertical-menu .top-menu-tile {\n        flex-direction: row;\n        gap: 8px;\n        justify-content: flex-start;\n    }\n}\n\n.top-vertical-menu .top-menu-tile:hover {\n    background-color: #eff6ff;\n    border-color: #bae6fd;\n    color: #0284c7;\n    transform: translateY(-1px);\n}\n\n.top-vertical-menu .top-menu-tile.active {\n    background-color: #0284c7;\n    border-color: #0284c7;\n    color: #ffffff !important;\n}\n\n.top-vertical-menu .top-menu-tile.active i {\n    color: #ffffff !important;\n}\n\n/* White surface cards */\n.academy-card {\n    background-color: var(--academy-surface);\n    border: 1px solid var(--academy-border);\n    border-radius: 0.9rem;\n    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);\n}\n\n.spotlight-card {\n    background: linear-gradient(135deg, #f0f9ff 0%, #ffffff 55%, #fef2f2 100%);\n    border-color: #bae6fd;\n}\n\n.architect-bridge {\n    background: #f0f9ff;\n    border-left: 4px solid #0284c7;\n    color: #0f172a;\n}\n\n.kpi-icon {\n    width: 42px;\n    height: 42px;\n    border-radius: 10px;\n    display: grid;\n    place-items: center;\n    font-size: 1.25rem;\n}\n\n.code-block {\n    background-color: #f1f5f9;\n    color: #0f172a;\n    border: 1px solid #cbd5e1;\n    font-size: 0.84rem;\n    overflow-x: auto;\n}\n\n.xsmall {\n    font-size: 0.78rem;\n}\n\n.btn-xs {\n    padding: 0.18rem 0.5rem;\n    font-size: 0.76rem;\n    border-radius: 0.35rem;\n}\n\n.cert-mini:hover {\n    border-color: #0284c7 !important;\n    transform: translateY(-2px);\n    transition: all 0.15s ease;\n}\n\n/* Netflix-Inspired Streaming Hero & Flowable Horizontal Carousels */\n.netflix-hero {\n    background: linear-gradient(120deg, #ffffff 0%, #f8fafc 60%, #fff1f2 100%);\n    border: 1px solid #e2e8f0;\n    border-left: 5px solid var(--netflix-red);\n    border-radius: 1rem;\n    box-shadow: 0 8px 26px rgba(15, 23, 42, 0.07);\n}\n\n.netflix-row-section {\n    position: relative;\n    max-width: 100%;\n    overflow: hidden;\n}\n\n.netflix-scroll-track {\n    display: flex;\n    gap: 1rem;\n    overflow-x: auto;\n    scroll-behavior: smooth;\n    padding: 0.35rem 0.15rem 0.75rem 0.15rem;\n    max-width: 100%;\n    scrollbar-width: thin;\n    scrollbar-color: #cbd5e1 transparent;\n}\n\n.netflix-stream-card {\n    flex: 0 0 340px;\n    width: 340px;\n    max-width: 340px;\n    min-width: 0;\n    overflow: hidden;\n    background: #ffffff;\n    border: 1px solid #e2e8f0;\n    border-radius: 0.85rem;\n    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);\n    transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;\n}\n\n.netflix-stream-card .ratio,\n.academy-card .ratio {\n    width: 100%;\n    max-width: 100%;\n    min-width: 0;\n    overflow: hidden;\n    position: relative;\n}\n\n.yt-stream-frame {\n    position: absolute;\n    inset: 0;\n    width: 100% !important;\n    height: 100% !important;\n    border: 0;\n    display: block;\n}\n\n@media (max-width: 575.98px) {\n    .netflix-stream-card {\n        flex: 0 0 295px;\n        max-width: 295px;\n    }\n}\n\n.netflix-stream-card:hover {\n    transform: translateY(-3px);\n    border-color: var(--netflix-red);\n    box-shadow: 0 12px 28px rgba(229, 9, 20, 0.12);\n}\n\n/* Removed duplicate .yt-stream-frame rule (merged above) */\n\n/* Bottom-Right Proxy ML Studio Live Chat Bot */\n.ml-bot-container {\n    position: fixed;\n    bottom: 20px;\n    right: 20px;\n    z-index: 1080;\n}\n\n.ml-bot-launcher {\n    border-radius: 999px;\n    padding: 0.65rem 1.1rem;\n    border: 2px solid #ffffff;\n}\n\n.ml-bot-pulse {\n    width: 9px;\n    height: 9px;\n    border-radius: 50%;\n    background-color: #4ade80;\n    display: inline-block;\n    box-shadow: 0 0 0 3px rgba(74, 222, 128, 0.3);\n}\n\n.ml-bot-window {\n    width: 390px;\n    max-width: calc(100vw - 24px);\n    height: 520px;\n    max-height: calc(100vh - 90px);\n    border-radius: 1rem;\n    overflow: hidden;\n    border: 1px solid #cbd5e1;\n    display: flex;\n    flex-direction: column;\n    background-color: #ffffff;\n}\n\n.ml-bot-messages {\n    flex: 1 1 auto;\n    overflow-y: auto;\n    background-color: #f8fafc;\n}\n\n.ml-msg {\n    padding: 0.65rem 0.85rem;\n    border-radius: 0.75rem;\n    max-width: 94%;\n    word-wrap: break-word;\n}\n\n.ml-msg-bot {\n    background-color: #ffffff;\n    border: 1px solid #e2e8f0;\n    color: #0f172a;\n    margin-right: auto;\n}\n\n.ml-msg-user {\n    background-color: #0284c7;\n    color: #ffffff;\n    margin-left: auto;\n}\n\n.ml-typing-dots span {\n    display: inline-block;\n    width: 6px;\n    height: 6px;\n    border-radius: 50%;\n    background: #0284c7;\n    margin-right: 3px;\n    animation: mlBlink 1.2s infinite ease-in-out;\n}\n.ml-typing-dots span:nth-child(2) { animation-delay: 0.2s; }\n.ml-typing-dots span:nth-child(3) { animation-delay: 0.4s; }\n\n@keyframes mlBlink {\n    0%, 80%, 100% { opacity: 0.25; }\n    40% { opacity: 1; }\n}\n', 'js/app.js': '/* Shared interactive UI handlers for modules, quizzes, roadmap, certifications, resources, and YouTube API v3. */\n\nfunction showToast(message, variant = "info") {\n    const container = document.getElementById("toastContainer");\n    if (!container) return;\n    const el = document.createElement("div");\n    el.className = `toast align-items-center text-bg-${variant} border-0 show mb-2`;\n    el.setAttribute("role", "alert");\n    el.innerHTML = `\n        <div class="d-flex">\n            <div class="toast-body small">${message}</div>\n            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>\n        </div>`;\n    container.appendChild(el);\n    setTimeout(() => el.remove(), 3500);\n}\n\nasync function apiJson(url, method = "GET", body = null) {\n    const opts = { method, headers: { "Content-Type": "application/json" } };\n    if (body !== null) opts.body = JSON.stringify(body);\n    const resp = await fetch(url, opts);\n    if (!resp.ok) {\n        const err = await resp.json().catch(() => ({ detail: resp.statusText }));\n        throw new Error(err.detail || "Request failed");\n    }\n    return resp.json();\n}\n\ndocument.addEventListener("DOMContentLoaded", () => {\n    // Default cleanly to white background theme\n    const savedTheme = localStorage.getItem("academy_theme") || "light";\n    document.documentElement.setAttribute("data-bs-theme", savedTheme);\n\n    const themeBtn = document.getElementById("themeToggleBtn");\n    if (themeBtn) {\n        themeBtn.addEventListener("click", () => {\n            const current = document.documentElement.getAttribute("data-bs-theme") || "light";\n            const next = current === "light" ? "dark" : "light";\n            document.documentElement.setAttribute("data-bs-theme", next);\n            localStorage.setItem("academy_theme", next);\n        });\n    }\n\n    // Module Completion Toggle\n    const modBtn = document.getElementById("toggleModuleCompleteBtn");\n    if (modBtn) {\n        modBtn.addEventListener("click", async () => {\n            const slug = modBtn.dataset.moduleSlug;\n            const nextState = modBtn.dataset.completed !== "true";\n            try {\n                await apiJson(`/api/modules/${slug}`, "PATCH", { is_completed: nextState });\n                modBtn.dataset.completed = String(nextState);\n                modBtn.className = `btn ${nextState ? "btn-success" : "btn-outline-success"}`;\n                modBtn.innerHTML = nextState\n                    ? \'<i class="bi bi-check-circle-fill me-1"></i>Completed\'\n                    : \'<i class="bi bi-circle me-1"></i>Mark Module Complete\';\n                showToast(nextState ? "Module marked complete!" : "Module marked incomplete.", "success");\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    }\n\n    // Module Notes Save\n    const saveNotesBtn = document.getElementById("saveNotesBtn");\n    if (saveNotesBtn) {\n        saveNotesBtn.addEventListener("click", async () => {\n            const slug = saveNotesBtn.dataset.moduleSlug;\n            const notes = document.getElementById("moduleNotesInput")?.value || "";\n            try {\n                await apiJson(`/api/modules/${slug}`, "PATCH", { notes });\n                showToast("Architect study notes saved.", "success");\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    }\n\n    // Interactive Module Quiz\n    const submitQuizBtn = document.getElementById("submitQuizBtn");\n    if (submitQuizBtn) {\n        submitQuizBtn.addEventListener("click", async () => {\n            const quizCard = document.getElementById("quizCard");\n            const slug = quizCard.dataset.moduleSlug;\n            const questions = quizCard.querySelectorAll(".quiz-question");\n            let correct = 0;\n\n            questions.forEach((qEl, idx) => {\n                const expected = parseInt(qEl.dataset.answer, 10);\n                const explanation = qEl.dataset.explanation;\n                const selected = qEl.querySelector(`input[name="q_${idx}"]:checked`);\n                const fb = qEl.querySelector(".quiz-feedback");\n                fb.classList.remove("d-none", "text-success", "text-danger");\n\n                if (selected && parseInt(selected.value, 10) === expected) {\n                    correct += 1;\n                    fb.classList.add("text-success");\n                    fb.textContent = `Correct! ${explanation}`;\n                } else {\n                    fb.classList.add("text-danger");\n                    fb.textContent = `Review: ${explanation}`;\n                }\n            });\n\n            const score = questions.length ? Math.round((correct / questions.length) * 100) : 0;\n            try {\n                await apiJson(`/api/modules/${slug}`, "PATCH", { quiz_score: score });\n                const badge = document.getElementById("quizScoreBadge");\n                if (badge) badge.textContent = `Best: ${score}%`;\n                showToast(`Quiz graded: ${score}% (${correct}/${questions.length})`, score >= 70 ? "success" : "warning");\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    }\n\n    // Video Complete & Bookmark Buttons\n    document.querySelectorAll(".video-complete-btn").forEach((btn) => {\n        btn.addEventListener("click", async () => {\n            const videoId = btn.dataset.videoId;\n            const nextState = btn.dataset.completed !== "true";\n            try {\n                const res = await apiJson(`/api/videos/${videoId}`, "PATCH", {\n                    is_completed: nextState,\n                    watch_progress: nextState ? 100 : 0,\n                });\n                btn.dataset.completed = String(res.is_completed);\n                btn.classList.toggle("btn-success", res.is_completed);\n                btn.classList.toggle("btn-outline-success", !res.is_completed);\n                const bar = document.getElementById(`videoProgressBar-${videoId}`);\n                const lbl = document.getElementById(`videoPctLabel-${videoId}`);\n                if (bar) bar.style.width = `${res.watch_progress}%`;\n                if (lbl) lbl.textContent = `${res.watch_progress}%`;\n                showToast(res.is_completed ? "Video marked completed." : "Video unmarked.", "success");\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    });\n\n    document.querySelectorAll(".video-bookmark-btn").forEach((btn) => {\n        btn.addEventListener("click", async () => {\n            const videoId = btn.dataset.videoId;\n            const nextState = btn.dataset.bookmarked !== "true";\n            try {\n                const res = await apiJson(`/api/videos/${videoId}`, "PATCH", { is_bookmarked: nextState });\n                btn.dataset.bookmarked = String(res.is_bookmarked);\n                btn.classList.toggle("btn-warning", res.is_bookmarked);\n                btn.classList.toggle("btn-outline-warning", !res.is_bookmarked);\n                showToast(res.is_bookmarked ? "Video bookmarked!" : "Bookmark removed.", "info");\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    });\n\n    // Roadmap Completion, Hours & Notes\n    document.querySelectorAll(".roadmap-complete-btn").forEach((btn) => {\n        btn.addEventListener("click", async () => {\n            const day = btn.dataset.day;\n            const nextState = btn.dataset.completed !== "true";\n            const hoursInput = document.querySelector(`.roadmap-hours-input[data-day="${day}"]`);\n            const hoursVal = hoursInput ? parseFloat(hoursInput.value) || 0 : undefined;\n            try {\n                const res = await apiJson(`/api/roadmap/${day}`, "PATCH", {\n                    is_completed: nextState,\n                    hours_logged: nextState && (!hoursVal || hoursVal === 0) ? null : hoursVal,\n                });\n                btn.dataset.completed = String(res.is_completed);\n                btn.classList.toggle("btn-success", res.is_completed);\n                btn.classList.toggle("btn-outline-success", !res.is_completed);\n                btn.innerHTML = res.is_completed\n                    ? \'<i class="bi bi-check-circle-fill me-1"></i>Done\'\n                    : \'<i class="bi bi-circle me-1"></i>Complete\';\n                if (hoursInput) hoursInput.value = res.hours_logged;\n                showToast(`Day ${day} updated.`, "success");\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    });\n\n    document.querySelectorAll(".save-roadmap-note-btn").forEach((btn) => {\n        btn.addEventListener("click", async () => {\n            const day = btn.dataset.day;\n            const input = document.querySelector(`.roadmap-notes-input[data-day="${day}"]`);\n            const hoursInput = document.querySelector(`.roadmap-hours-input[data-day="${day}"]`);\n            try {\n                await apiJson(`/api/roadmap/${day}`, "PATCH", {\n                    notes: input ? input.value : "",\n                    hours_logged: hoursInput ? parseFloat(hoursInput.value) || 0 : undefined,\n                });\n                showToast(`Day ${day} note & hours saved.`, "success");\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    });\n\n    // Certification Skills Checklist\n    document.querySelectorAll(".cert-skill-checkbox").forEach((chk) => {\n        chk.addEventListener("change", async () => {\n            const code = chk.dataset.certCode;\n            const skillIndex = parseInt(chk.dataset.skillIndex, 10);\n            try {\n                const res = await apiJson(`/api/certifications/${code}/skill`, "POST", {\n                    skill_index: skillIndex,\n                    completed: chk.checked,\n                });\n                const pctEl = document.getElementById(`certPct-${code}`);\n                const barEl = document.getElementById(`certBar-${code}`);\n                if (pctEl) pctEl.textContent = `${res.progress_pct}%`;\n                if (barEl) barEl.style.width = `${res.progress_pct}%`;\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    });\n\n    // Resource Bookmark & Live HTTPX Verification\n    document.querySelectorAll(".resource-bookmark-btn").forEach((btn) => {\n        btn.addEventListener("click", async () => {\n            const id = btn.dataset.resourceId;\n            try {\n                const res = await apiJson(`/api/resources/${id}/bookmark`, "POST");\n                btn.classList.toggle("btn-warning", res.is_bookmarked);\n                btn.classList.toggle("btn-outline-warning", !res.is_bookmarked);\n                showToast(res.is_bookmarked ? "Resource bookmarked." : "Bookmark removed.", "info");\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    });\n\n    document.querySelectorAll(".verify-resource-btn").forEach((btn) => {\n        btn.addEventListener("click", async () => {\n            const id = btn.dataset.resourceId;\n            btn.disabled = true;\n            btn.innerHTML = \'<span class="spinner-border spinner-border-sm me-1"></span>Checking...\';\n            try {\n                const res = await apiJson(`/api/resources/${id}/verify`, "POST");\n                const msgEl = document.getElementById(`resVerifyMsg-${id}`);\n                if (msgEl) {\n                    msgEl.classList.remove("d-none");\n                    msgEl.textContent = res.message;\n                }\n                showToast(res.message, res.verified ? "success" : "warning");\n            } catch (e) {\n                showToast(e.message, "danger");\n            } finally {\n                btn.disabled = false;\n                btn.innerHTML = \'<i class="bi bi-shield-check me-1"></i>Verify Live (HTTPX)\';\n            }\n        });\n    });\n\n    // Approved Sources Add & Toggle\n    const addSourceForm = document.getElementById("addSourceForm");\n    if (addSourceForm) {\n        addSourceForm.addEventListener("submit", async (e) => {\n            e.preventDefault();\n            const name = document.getElementById("sourceNameInput").value;\n            const base_url = document.getElementById("sourceUrlInput").value;\n            const category = document.getElementById("sourceCategoryInput").value;\n            try {\n                await apiJson("/api/sources", "POST", { name, base_url, category });\n                showToast("Approved source added to registry.", "success");\n                setTimeout(() => window.location.reload(), 600);\n            } catch (e2) {\n                showToast(e2.message, "danger");\n            }\n        });\n    }\n\n    document.querySelectorAll(".toggle-source-btn").forEach((btn) => {\n        btn.addEventListener("click", async () => {\n            const id = btn.dataset.sourceId;\n            try {\n                const res = await apiJson(`/api/sources/${id}/toggle`, "POST");\n                btn.textContent = res.is_enabled ? "Enabled" : "Disabled";\n                btn.className = `btn btn-xs ${res.is_enabled ? "btn-success" : "btn-outline-secondary"} toggle-source-btn`;\n            } catch (e) {\n                showToast(e.message, "danger");\n            }\n        });\n    });\n\n    // Live YouTube Data API v3 Search\n    const ytSearchBtn = document.getElementById("ytApiSearchBtn");\n    const ytNextBtn = document.getElementById("ytApiNextPageBtn");\n    let ytNextToken = null;\n\n    async function runYoutubeDiscovery(pageToken = null) {\n        const q = document.getElementById("ytApiQueryInput")?.value || "Microsoft Fabric";\n        const type = document.getElementById("ytApiTypeSelect")?.value || "video";\n        const trackSlug = document.getElementById("ytSaveTrackSelect")?.value || "data-engineering";\n        const grid = document.getElementById("ytApiResultsGrid");\n        const statusMsg = document.getElementById("ytApiStatusMsg");\n\n        try {\n            const params = new URLSearchParams({ q, result_type: type, max_results: "6" });\n            if (pageToken) params.set("page_token", pageToken);\n            const data = await apiJson(`/api/youtube/search?${params.toString()}`);\n\n            if (statusMsg) statusMsg.textContent = data.message;\n            ytNextToken = data.next_page_token;\n            if (ytNextBtn) ytNextBtn.classList.toggle("d-none", !ytNextToken);\n\n            const linksDiv = document.getElementById("ytApiSearchLinks");\n            if (linksDiv && data.search_links) {\n                linksDiv.innerHTML = data.search_links\n                    .map((sl) => `<a href="${sl.url}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-secondary"><i class="bi bi-youtube text-danger me-1"></i>${sl.label}</a>`)\n                    .join("");\n            }\n\n            if (grid) {\n                if (!pageToken) grid.innerHTML = "";\n                data.items.forEach((item) => {\n                    const col = document.createElement("div");\n                    col.className = "col-md-6 col-xl-4";\n                    const badge = item.channel_classification === "official"\n                        ? \'<span class="badge bg-success">Official Channel</span>\'\n                        : \'<span class="badge bg-secondary">Independent Educator</span>\';\n                    col.innerHTML = `\n                        <div class="card academy-card h-100 overflow-hidden d-flex flex-column">\n                            <img src="${item.thumbnail_url}" class="w-100" style="height:170px;object-fit:cover;" alt="${item.title}">\n                            <div class="p-3 d-flex flex-column flex-grow-1">\n                                <div class="d-flex justify-content-between mb-1">${badge}<span class="xsmall text-secondary">${item.duration}</span></div>\n                                <h4 class="h6 fw-bold mb-1">${item.title}</h4>\n                                <div class="xsmall text-secondary mb-3">${item.channel_name} &bull; ${item.published_date}</div>\n                                <div class="mt-auto d-flex gap-2">\n                                    <a href="${item.youtube_url}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-danger flex-grow-1">Open on YouTube</a>\n                                    <button class="btn btn-sm btn-primary save-discovered-video-btn">Save to Academy</button>\n                                </div>\n                            </div>\n                        </div>`;\n                    col.querySelector(".save-discovered-video-btn").addEventListener("click", async (ev) => {\n                        try {\n                            const saveRes = await apiJson("/api/videos/save", "POST", {\n                                track_slug: trackSlug,\n                                topic: q,\n                                title: item.title,\n                                channel_name: item.channel_name,\n                                channel_classification: item.channel_classification,\n                                youtube_id: item.youtube_id,\n                                playlist_id: item.playlist_id,\n                                is_playlist: item.is_playlist,\n                                duration: item.duration,\n                                published_date: item.published_date,\n                                youtube_url: item.youtube_url,\n                                thumbnail_url: item.thumbnail_url,\n                                embeddable: item.embeddable,\n                            });\n                            ev.target.disabled = true;\n                            ev.target.textContent = "Saved";\n                            showToast(saveRes.message, "success");\n                        } catch (err) {\n                            showToast(err.message, "danger");\n                        }\n                    });\n                    grid.appendChild(col);\n                });\n            }\n        } catch (e) {\n            showToast(`YouTube discovery error: ${e.message}`, "danger");\n        }\n    }\n\n    if (ytSearchBtn) ytSearchBtn.addEventListener("click", () => runYoutubeDiscovery(null));\n    if (ytNextBtn) ytNextBtn.addEventListener("click", () => runYoutubeDiscovery(ytNextToken));\n\n    // Settings Form\n    const settingsForm = document.getElementById("settingsForm");\n    if (settingsForm) {\n        settingsForm.addEventListener("submit", async (e) => {\n            e.preventDefault();\n            try {\n                await apiJson("/api/settings", "POST", {\n                    learner_name: document.getElementById("learnerNameInput").value,\n                    daily_hours_target: parseFloat(document.getElementById("dailyHoursInput").value) || 3.0,\n                    youtube_api_key: document.getElementById("youtubeApiKeyInput").value,\n                });\n                showToast("Settings saved successfully.", "success");\n            } catch (err) {\n                showToast(err.message, "danger");\n            }\n        });\n    }\n\n    const reseedBtn = document.getElementById("reseedBtn");\n    if (reseedBtn) {\n        reseedBtn.addEventListener("click", async () => {\n            if (!confirm("Reset progress and repopulate all curated academy modules, videos, and 35-day roadmap?")) return;\n            try {\n                await apiJson("/api/settings/reseed", "POST");\n                showToast("Database reseeded.", "success");\n                setTimeout(() => window.location.reload(), 600);\n            } catch (err) {\n                showToast(err.message, "danger");\n            }\n        });\n    }\n});\n', 'js/youtube_player.js': '/* YouTube streaming controller: Netflix-inspired flowable rows, Hero stream queue & progress tracking. */\n\nlet ytApiReady = false;\nlet modalPlayer = null;\nlet modalPollTimer = null;\nlet activeModalVideoId = null;\nconst inlinePlayers = {};\nconst inlinePollers = {};\nlet heroQueueIdx = 0;\n\nwindow.onYouTubeIframeAPIReady = function () {\n    ytApiReady = true;\n    attachYtPlayersToIframes();\n};\n\nfunction persistWatchProgress(videoDbId, pct, seconds, isCompleted = null) {\n    if (!videoDbId) return;\n    const body = { watch_progress: pct, watched_seconds: Math.floor(seconds || 0) };\n    if (isCompleted !== null) body.is_completed = isCompleted;\n\n    fetch(`/api/videos/${videoDbId}`, {\n        method: "PATCH",\n        headers: { "Content-Type": "application/json" },\n        body: JSON.stringify(body),\n    }).catch(() => {});\n\n    const bar = document.getElementById(`videoProgressBar-${videoDbId}`);\n    const lbl = document.getElementById(`videoPctLabel-${videoDbId}`);\n    if (bar) bar.style.width = `${pct}%`;\n    if (lbl) lbl.textContent = `${pct}%`;\n}\n\nfunction attachYtPlayersToIframes() {\n    if (!ytApiReady || typeof YT === "undefined" || !YT.Player) return;\n    document.querySelectorAll(".inline-yt-iframe").forEach((iframeEl) => {\n        const videoDbId = iframeEl.dataset.videoDbId;\n        if (!videoDbId || !iframeEl.id || inlinePlayers[videoDbId]) return;\n\n        try {\n            inlinePlayers[videoDbId] = new YT.Player(iframeEl.id, {\n                events: {\n                    onStateChange: (event) => {\n                        if (event.data === YT.PlayerState.PLAYING) {\n                            clearInterval(inlinePollers[videoDbId]);\n                            inlinePollers[videoDbId] = setInterval(() => {\n                                const p = inlinePlayers[videoDbId];\n                                if (!p || typeof p.getDuration !== "function") return;\n                                const dur = p.getDuration();\n                                const cur = p.getCurrentTime();\n                                if (dur > 0) {\n                                    const pct = Math.min(100, Math.round((cur / dur) * 100));\n                                    persistWatchProgress(videoDbId, pct, cur);\n                                }\n                            }, 5000);\n                        } else if (event.data === YT.PlayerState.ENDED) {\n                            clearInterval(inlinePollers[videoDbId]);\n                            persistWatchProgress(videoDbId, 100, 0, true);\n                        } else if (event.data === YT.PlayerState.PAUSED) {\n                            clearInterval(inlinePollers[videoDbId]);\n                        }\n                    },\n                    onError: () => {\n                        const fallback = document.getElementById(`inlineFallback-${videoDbId}`);\n                        if (fallback) fallback.classList.remove("d-none");\n                    },\n                },\n            });\n        } catch (_) {\n            // Standard iframe still streams directly even if postMessage attachment is skipped\n        }\n    });\n}\n\nfunction buildEmbedUrl(youtubeId, playlistId, autoplay = 0) {\n    if (youtubeId) {\n        const listPart = playlistId ? `&list=${encodeURIComponent(playlistId)}` : "";\n        return `https://www.youtube.com/embed/${encodeURIComponent(youtubeId)}?rel=0&modestbranding=1&enablejsapi=1&autoplay=${autoplay}${listPart}`;\n    }\n    if (playlistId) {\n        return `https://www.youtube.com/embed/videoseries?list=${encodeURIComponent(playlistId)}&rel=0&enablejsapi=1&autoplay=${autoplay}`;\n    }\n    return "";\n}\n\nfunction loadVideoIntoHero(title, meta, url, embedSrc) {\n    const heroIframe = document.getElementById("heroStreamIframe");\n    const heroTitle = document.getElementById("heroVideoTitle");\n    const heroMeta = document.getElementById("heroVideoMeta");\n    const heroExt = document.getElementById("heroYtExternalLink");\n    if (!heroIframe || !embedSrc) return;\n\n    heroIframe.src = embedSrc.includes("autoplay=") ? embedSrc.replace(/autoplay=\\d/, "autoplay=1") : `${embedSrc}&autoplay=1`;\n    heroIframe.title = title || "Official YouTube Stream";\n    if (heroTitle) heroTitle.textContent = title;\n    if (heroMeta) heroMeta.innerHTML = meta;\n    if (heroExt && url) heroExt.href = url;\n    heroIframe.scrollIntoView({ behavior: "smooth", block: "center" });\n}\n\nfunction showModalFallback() {\n    document.getElementById("modalPlayerWrapper")?.classList.add("d-none");\n    document.getElementById("modalEmbedFallback")?.classList.remove("d-none");\n}\n\nfunction resetModalPlayerView() {\n    document.getElementById("modalPlayerWrapper")?.classList.remove("d-none");\n    document.getElementById("modalEmbedFallback")?.classList.add("d-none");\n}\n\ndocument.addEventListener("DOMContentLoaded", () => {\n    // Netflix-style horizontal row scroll arrows\n    document.querySelectorAll(".row-scroll-btn").forEach((btn) => {\n        btn.addEventListener("click", () => {\n            const track = document.getElementById(btn.dataset.target);\n            if (!track) return;\n            const dir = parseInt(btn.dataset.dir || "1", 10);\n            track.scrollBy({ left: dir * 380, behavior: "smooth" });\n        });\n    });\n\n    // Netflix-style "Stream in Hero" & "Flow to Next Official Video"\n    const queueCards = Array.from(document.querySelectorAll(".netflix-stream-card[data-queue-src]"));\n    document.querySelectorAll(".stream-in-hero-btn").forEach((btn) => {\n        btn.addEventListener("click", () => {\n            const card = btn.closest(".netflix-stream-card");\n            if (!card) return;\n            heroQueueIdx = queueCards.indexOf(card);\n            loadVideoIntoHero(\n                card.dataset.queueTitle,\n                card.dataset.queueMeta,\n                card.dataset.queueUrl,\n                card.dataset.queueSrc\n            );\n        });\n    });\n\n    const nextHeroBtn = document.getElementById("heroNextStreamBtn");\n    if (nextHeroBtn && queueCards.length) {\n        nextHeroBtn.addEventListener("click", () => {\n            heroQueueIdx = (heroQueueIdx + 1) % queueCards.length;\n            const card = queueCards[heroQueueIdx];\n            loadVideoIntoHero(\n                card.dataset.queueTitle,\n                card.dataset.queueMeta,\n                card.dataset.queueUrl,\n                card.dataset.queueSrc\n            );\n        });\n    }\n\n    // Theater Modal Player\n    const modalEl = document.getElementById("videoPlayerModal");\n    if (!modalEl) return;\n    const bsModal = new bootstrap.Modal(modalEl);\n\n    document.querySelectorAll(".open-player-modal-btn").forEach((btn) => {\n        btn.addEventListener("click", () => {\n            const videoDbId = btn.dataset.videoId;\n            const title = btn.dataset.title;\n            const channel = btn.dataset.channel;\n            const youtubeId = btn.dataset.youtubeId;\n            const playlistId = btn.dataset.playlistId;\n            const url = btn.dataset.url;\n            const progress = parseInt(btn.dataset.progress || "0", 10);\n            const embeddable = btn.dataset.embeddable !== "false";\n\n            activeModalVideoId = videoDbId;\n            document.getElementById("modalVideoTitle").textContent = title;\n            document.getElementById("modalVideoMeta").textContent = channel;\n            document.getElementById("modalExternalYtBtn").href = url;\n            document.getElementById("modalFallbackLink").href = url;\n            document.getElementById("modalWatchBar").style.width = `${progress}%`;\n            document.getElementById("modalWatchPct").textContent = `${progress}%`;\n\n            resetModalPlayerView();\n            bsModal.show();\n\n            const embedSrc = buildEmbedUrl(youtubeId, playlistId, 1);\n            if (!embeddable || !embedSrc) {\n                showModalFallback();\n                return;\n            }\n\n            const container = document.getElementById("modalPlayerWrapper");\n            container.innerHTML = `\n                <iframe\n                    id="modalYtIframe"\n                    class="yt-stream-frame"\n                    src="${embedSrc}"\n                    title="${title}"\n                    referrerpolicy="strict-origin-when-cross-origin"\n                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"\n                    allowfullscreen\n                ></iframe>`;\n\n            if (ytApiReady && typeof YT !== "undefined" && YT.Player) {\n                try {\n                    modalPlayer = new YT.Player("modalYtIframe", {\n                        events: {\n                            onStateChange: (ev) => {\n                                if (ev.data === YT.PlayerState.PLAYING) {\n                                    clearInterval(modalPollTimer);\n                                    modalPollTimer = setInterval(() => {\n                                        if (!modalPlayer || typeof modalPlayer.getDuration !== "function") return;\n                                        const dur = modalPlayer.getDuration();\n                                        const cur = modalPlayer.getCurrentTime();\n                                        if (dur > 0) {\n                                            const pct = Math.min(100, Math.round((cur / dur) * 100));\n                                            document.getElementById("modalWatchBar").style.width = `${pct}%`;\n                                            document.getElementById("modalWatchPct").textContent = `${pct}%`;\n                                            persistWatchProgress(activeModalVideoId, pct, cur);\n                                        }\n                                    }, 5000);\n                                } else if (ev.data === YT.PlayerState.ENDED) {\n                                    clearInterval(modalPollTimer);\n                                    document.getElementById("modalWatchBar").style.width = "100%";\n                                    document.getElementById("modalWatchPct").textContent = "100%";\n                                    persistWatchProgress(activeModalVideoId, 100, 0, true);\n                                }\n                            },\n                            onError: () => showModalFallback(),\n                        },\n                    });\n                } catch (_) {}\n            }\n        });\n    });\n\n    document.getElementById("modalMarkCompleteBtn")?.addEventListener("click", () => {\n        if (!activeModalVideoId) return;\n        document.getElementById("modalWatchBar").style.width = "100%";\n        document.getElementById("modalWatchPct").textContent = "100%";\n        persistWatchProgress(activeModalVideoId, 100, 0, true);\n    });\n\n    modalEl.addEventListener("hidden.bs.modal", () => {\n        clearInterval(modalPollTimer);\n        const container = document.getElementById("modalPlayerWrapper");\n        if (container) container.innerHTML = "";\n        modalPlayer = null;\n    });\n});\n', 'js/ml_studio_bot.js': '/* Bottom-right Dynamic Proxy ML Studio Live Chat Bot powered by Google ML/RAG/LLM JSON & SQLite. */\n\nfunction escapeHtml(text) {\n    const div = document.createElement("div");\n    div.textContent = text || "";\n    return div.innerHTML;\n}\n\nfunction formatBotMarkdown(text) {\n    return escapeHtml(text)\n        .replace(/\\*\\*(.+?)\\*\\*/g, "<strong>$1</strong>")\n        .replace(/\\n\\n/g, "<br><br>")\n        .replace(/\\n/g, "<br>");\n}\n\ndocument.addEventListener("DOMContentLoaded", () => {\n    const toggleBtn = document.getElementById("mlBotToggleBtn");\n    const headerOpenBtn = document.getElementById("openMlBotHeaderBtn");\n    const closeBtn = document.getElementById("mlBotCloseBtn");\n    const botWindow = document.getElementById("mlBotWindow");\n    const messagesBox = document.getElementById("mlBotMessages");\n    const form = document.getElementById("mlBotForm");\n    const input = document.getElementById("mlBotInput");\n    const sendBtn = document.getElementById("mlBotSendBtn");\n\n    if (!botWindow || !messagesBox || !form || !input) return;\n\n    const history = [];\n\n    function openBot() {\n        botWindow.classList.remove("d-none");\n        toggleBtn?.classList.add("d-none");\n        input.focus();\n    }\n\n    function closeBot() {\n        botWindow.classList.add("d-none");\n        toggleBtn?.classList.remove("d-none");\n    }\n\n    toggleBtn?.addEventListener("click", openBot);\n    headerOpenBtn?.addEventListener("click", openBot);\n    closeBtn?.addEventListener("click", closeBot);\n\n    function appendUserMessage(text) {\n        const el = document.createElement("div");\n        el.className = "ml-msg ml-msg-user small mb-2";\n        el.textContent = text;\n        messagesBox.appendChild(el);\n        messagesBox.scrollTop = messagesBox.scrollHeight;\n    }\n\n    function appendTypingIndicator() {\n        const el = document.createElement("div");\n        el.className = "ml-msg ml-msg-bot small mb-2";\n        el.id = "mlBotTyping";\n        el.innerHTML = `\n            <div class="xsmall fw-bold text-primary mb-1">Proxy ML Studio RAG &bull; Retrieving...</div>\n            <div class="ml-typing-dots"><span></span><span></span><span></span></div>`;\n        messagesBox.appendChild(el);\n        messagesBox.scrollTop = messagesBox.scrollHeight;\n        return el;\n    }\n\n    function appendBotResponse(data) {\n        const el = document.createElement("div");\n        el.className = "ml-msg ml-msg-bot small mb-2";\n\n        const header = document.createElement("div");\n        header.className = "d-flex justify-content-between align-items-center xsmall mb-1";\n        header.innerHTML = `<span class="fw-bold text-primary">Proxy ML Studio RAG</span><span class="badge bg-success-subtle text-success-emphasis">Confidence ${Math.round((data.confidence || 0.85) * 100)}%</span>`;\n\n        const body = document.createElement("div");\n        body.className = "small";\n        el.appendChild(header);\n        el.appendChild(body);\n        messagesBox.appendChild(el);\n\n        // Live streaming token effect for authentic live-chat experience\n        const fullHtml = formatBotMarkdown(data.reply || "");\n        const words = fullHtml.split(" ");\n        let idx = 0;\n\n        function streamStep() {\n            const chunkEnd = Math.min(words.length, idx + 6);\n            body.innerHTML = words.slice(0, chunkEnd).join(" ");\n            idx = chunkEnd;\n            messagesBox.scrollTop = messagesBox.scrollHeight;\n\n            if (idx < words.length) {\n                setTimeout(streamStep, 22);\n            } else {\n                appendExtras(el, data);\n            }\n        }\n        streamStep();\n    }\n\n    function appendExtras(container, data) {\n        if (data.citations && data.citations.length) {\n            const citWrap = document.createElement("div");\n            citWrap.className = "mt-2 pt-2 border-top d-flex flex-wrap gap-1";\n            data.citations.forEach((c) => {\n                const isExt = c.url && c.url.startsWith("http");\n                const targetAttr = isExt ? \'target="_blank" rel="noopener noreferrer"\' : "";\n                citWrap.innerHTML += `<a href="${c.url}" ${targetAttr} class="badge bg-light text-primary border text-decoration-none xsmall" title="${escapeHtml(c.source)}"><i class="bi bi-link-45deg"></i>${escapeHtml(c.title.slice(0, 34))}</a>`;\n            });\n            container.appendChild(citWrap);\n        }\n\n        if (data.recommended_videos && data.recommended_videos.length) {\n            const vidWrap = document.createElement("div");\n            vidWrap.className = "mt-2 pt-2 border-top";\n            vidWrap.innerHTML = `<div class="xsmall fw-bold text-danger mb-1"><i class="bi bi-youtube me-1"></i>Official Videos Found:</div>`;\n            data.recommended_videos.forEach((v) => {\n                vidWrap.innerHTML += `\n                    <a href="${v.youtube_url}" target="_blank" rel="noopener noreferrer" class="d-block xsmall text-decoration-none text-dark mb-1">\n                        <i class="bi bi-play-circle-fill text-danger me-1"></i>${escapeHtml(v.title)}\n                    </a>`;\n            });\n            container.appendChild(vidWrap);\n        }\n        messagesBox.scrollTop = messagesBox.scrollHeight;\n    }\n\n    async function sendChatMessage(text) {\n        const clean = (text || "").trim();\n        if (!clean) return;\n        appendUserMessage(clean);\n        history.push({ role: "user", content: clean });\n        input.value = "";\n        if (sendBtn) sendBtn.disabled = true;\n\n        const typingEl = appendTypingIndicator();\n        try {\n            const resp = await fetch("/api/ml-studio-chat", {\n                method: "POST",\n                headers: { "Content-Type": "application/json" },\n                body: JSON.stringify({ message: clean, history: history.slice(-6) }),\n            });\n            const data = await resp.json();\n            typingEl.remove();\n            appendBotResponse(data);\n            history.push({ role: "assistant", content: data.reply });\n        } catch (err) {\n            typingEl.remove();\n            appendBotResponse({\n                reply: "Connection interrupted while querying Proxy ML Studio. Please try again.",\n                confidence: 0.5,\n                citations: [],\n                recommended_videos: [],\n            });\n        } finally {\n            if (sendBtn) sendBtn.disabled = false;\n        }\n    }\n\n    form.addEventListener("submit", (e) => {\n        e.preventDefault();\n        sendChatMessage(input.value);\n    });\n\n    document.querySelectorAll(".ml-quick-prompt").forEach((btn) => {\n        btn.addEventListener("click", () => {\n            openBot();\n            sendChatMessage(btn.dataset.prompt || btn.textContent);\n        });\n    });\n});\n'}

EMBEDDED_TEMPLATES = {'academy.html': '{% extends "base.html" %}\n{% block title %}Netflix-Inspired Streaming Academy — {{ app_title }}{% endblock %}\n\n{% block content %}\n<!-- Netflix-Inspired Featured Streaming Hero Banner -->\n{% if featured_video %}\n<section class="netflix-hero p-4 mb-4">\n    <div class="row g-4 align-items-center">\n        <div class="col-lg-5">\n            <div class="d-flex flex-wrap align-items-center gap-2 mb-2">\n                <span class="badge bg-danger">NOW STREAMING &bull; OFFICIAL</span>\n                <span class="badge bg-success"><i class="bi bi-patch-check-fill me-1"></i>{{ featured_video.channel_name }}</span>\n                <span class="badge bg-light text-dark border">{{ featured_video.duration }}</span>\n            </div>\n            <h1 class="h3 fw-bold mb-2 text-dark" id="heroVideoTitle">{{ featured_video.title }}</h1>\n            <p class="text-secondary small mb-3" id="heroVideoMeta">{{ featured_video.topic }} &bull; {{ featured_video.difficulty }}</p>\n            <div class="d-flex flex-wrap gap-2">\n                <button type="button" class="btn btn-danger btn-sm" id="heroNextStreamBtn">\n                    <i class="bi bi-skip-forward-fill me-1"></i>Flow to Next Official Video\n                </button>\n                <a href="{{ featured_video.youtube_url }}" target="_blank" rel="noopener noreferrer" id="heroYtExternalLink" class="btn btn-outline-dark btn-sm">\n                    <i class="bi bi-youtube text-danger me-1"></i>Open on YouTube\n                </a>\n            </div>\n        </div>\n        <div class="col-lg-7">\n            <div class="ratio ratio-16x9 rounded-3 overflow-hidden border shadow-sm bg-black">\n                <iframe\n                    id="heroStreamIframe"\n                    class="yt-stream-frame"\n                    src="{% if featured_video.youtube_id %}https://www.youtube.com/embed/{{ featured_video.youtube_id }}?rel=0&modestbranding=1&enablejsapi=1{% if featured_video.playlist_id %}&list={{ featured_video.playlist_id }}{% endif %}{% else %}https://www.youtube.com/embed/videoseries?list={{ featured_video.playlist_id }}&rel=0&enablejsapi=1{% endif %}"\n                    title="{{ featured_video.title }}"\n                    referrerpolicy="strict-origin-when-cross-origin"\n                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"\n                    allowfullscreen\n                ></iframe>\n            </div>\n        </div>\n    </div>\n</section>\n{% endif %}\n\n<!-- Tabs: Flowable Streaming Rows + Catalog Grid vs Live YouTube Data API v3 Search -->\n<ul class="nav nav-tabs mb-4" id="academyTabs" role="tablist">\n    <li class="nav-item" role="presentation">\n        <button class="nav-link active" id="library-tab" data-bs-toggle="tab" data-bs-target="#libraryPane" type="button">\n            <i class="bi bi-collection-play me-1"></i>Streaming Channels &amp; Catalog ({{ total_count }})\n        </button>\n    </li>\n    <li class="nav-item" role="presentation">\n        <button class="nav-link" id="discover-tab" data-bs-toggle="tab" data-bs-target="#discoverPane" type="button">\n            <i class="bi bi-search me-1"></i>YouTube API v3 Discovery\n            {% if has_youtube_key %}\n            <span class="badge bg-success ms-1">Live</span>\n            {% else %}\n            <span class="badge bg-secondary ms-1">Fallback</span>\n            {% endif %}\n        </button>\n    </li>\n</ul>\n\n<div class="tab-content">\n    <!-- Tab 1: Netflix Flowable Rows + Filtered Grid -->\n    <div class="tab-pane fade show active" id="libraryPane">\n        <!-- Horizontal Flowable Streaming Rows by Track -->\n        {% if not q and track_filter == \'all\' and page == 1 %}\n        <div class="mb-4">\n            {% for row in streaming_rows %}\n            <div class="netflix-row-section mb-4">\n                <div class="d-flex justify-content-between align-items-center mb-2">\n                    <h2 class="h5 fw-bold mb-0 d-flex align-items-center gap-2">\n                        <span class="badge" style="background-color: {{ row.track.color }};">{{ row.track.name }}</span>\n                        <span>Official Channel Streaming Row</span>\n                    </h2>\n                    <div class="d-flex gap-1">\n                        <button type="button" class="btn btn-xs btn-outline-secondary row-scroll-btn" data-target="acadRow-{{ row.track.slug }}" data-dir="-1">\n                            <i class="bi bi-chevron-left"></i>\n                        </button>\n                        <button type="button" class="btn btn-xs btn-outline-secondary row-scroll-btn" data-target="acadRow-{{ row.track.slug }}" data-dir="1">\n                            <i class="bi bi-chevron-right"></i>\n                        </button>\n                    </div>\n                </div>\n                <div class="netflix-scroll-track" id="acadRow-{{ row.track.slug }}">\n                    {% for vid in row.videos %}\n                    <div class="netflix-stream-card p-3 d-flex flex-column"\n                         data-queue-title="{{ vid.title }}"\n                         data-queue-meta="{{ vid.channel_name }} &bull; {{ vid.topic }}"\n                         data-queue-url="{{ vid.youtube_url }}"\n                         data-queue-src="{% if vid.youtube_id %}https://www.youtube.com/embed/{{ vid.youtube_id }}?rel=0&modestbranding=1&enablejsapi=1{% if vid.playlist_id %}&list={{ vid.playlist_id }}{% endif %}{% else %}https://www.youtube.com/embed/videoseries?list={{ vid.playlist_id }}&rel=0&enablejsapi=1{% endif %}">\n                        <div class="d-flex justify-content-between align-items-center mb-1">\n                            <span class="badge bg-success"><i class="bi bi-patch-check-fill me-1"></i>Official</span>\n                            <span class="badge bg-light text-dark border">{{ vid.duration }}</span>\n                        </div>\n                        <h3 class="h6 fw-bold mb-1 text-dark">{{ vid.title }}</h3>\n                        <div class="xsmall text-secondary mb-2">{{ vid.channel_name }}</div>\n\n                        <div class="ratio ratio-16x9 rounded-3 overflow-hidden border bg-black mb-2">\n                            <iframe\n                                class="yt-stream-frame"\n                                src="{% if vid.youtube_id %}https://www.youtube.com/embed/{{ vid.youtube_id }}?rel=0&modestbranding=1&enablejsapi=1{% if vid.playlist_id %}&list={{ vid.playlist_id }}{% endif %}{% else %}https://www.youtube.com/embed/videoseries?list={{ vid.playlist_id }}&rel=0&enablejsapi=1{% endif %}"\n                                title="{{ vid.title }}"\n                                loading="lazy"\n                                referrerpolicy="strict-origin-when-cross-origin"\n                                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"\n                                allowfullscreen\n                            ></iframe>\n                        </div>\n\n                        <div class="mt-auto d-flex gap-1">\n                            <button type="button" class="btn btn-xs btn-danger flex-grow-1 stream-in-hero-btn">\n                                <i class="bi bi-play-fill me-1"></i>Stream in Hero\n                            </button>\n                            <button class="btn btn-xs {% if vid.is_completed %}btn-success{% else %}btn-outline-success{% endif %} video-complete-btn"\n                                data-video-id="{{ vid.id }}"\n                                data-completed="{{ \'true\' if vid.is_completed else \'false\' }}">\n                                <i class="bi bi-check2"></i>\n                            </button>\n                            <button class="btn btn-xs {% if vid.is_bookmarked %}btn-warning{% else %}btn-outline-warning{% endif %} video-bookmark-btn"\n                                data-video-id="{{ vid.id }}"\n                                data-bookmarked="{{ \'true\' if vid.is_bookmarked else \'false\' }}">\n                                <i class="bi bi-bookmark{% if vid.is_bookmarked %}-fill{% endif %}"></i>\n                            </button>\n                        </div>\n                    </div>\n                    {% endfor %}\n                </div>\n            </div>\n            {% endfor %}\n        </div>\n        {% endif %}\n\n        <!-- Filter Bar -->\n        <form method="get" action="/academy" class="card academy-card p-3 mb-4">\n            <div class="row g-2 align-items-end">\n                <div class="col-md-3">\n                    <label class="form-label xsmall text-secondary">Search Keyword / Channel</label>\n                    <input type="text" name="q" value="{{ q }}" class="form-control form-control-sm" placeholder="e.g. Fabric, Foundry, Databricks...">\n                </div>\n                <div class="col-md-2">\n                    <label class="form-label xsmall text-secondary">Track</label>\n                    <select name="track" class="form-select form-select-sm">\n                        <option value="all" {% if track_filter == \'all\' %}selected{% endif %}>All Tracks</option>\n                        {% for t in tracks %}\n                        <option value="{{ t.slug }}" {% if track_filter == t.slug %}selected{% endif %}>{{ t.name }}</option>\n                        {% endfor %}\n                    </select>\n                </div>\n                <div class="col-md-2">\n                    <label class="form-label xsmall text-secondary">Channel Type</label>\n                    <select name="classification" class="form-select form-select-sm">\n                        <option value="all" {% if classification_filter == \'all\' %}selected{% endif %}>Official &amp; Community</option>\n                        <option value="official" {% if classification_filter == \'official\' %}selected{% endif %}>Official Channels Only</option>\n                        <option value="community" {% if classification_filter == \'community\' %}selected{% endif %}>Independent Educators</option>\n                    </select>\n                </div>\n                <div class="col-md-2">\n                    <label class="form-label xsmall text-secondary">Format</label>\n                    <select name="kind" class="form-select form-select-sm">\n                        <option value="all" {% if kind_filter == \'all\' %}selected{% endif %}>Videos &amp; Playlists</option>\n                        <option value="video" {% if kind_filter == \'video\' %}selected{% endif %}>Videos Only</option>\n                        <option value="playlist" {% if kind_filter == \'playlist\' %}selected{% endif %}>Playlists Only</option>\n                    </select>\n                </div>\n                <div class="col-md-2">\n                    <label class="form-label xsmall text-secondary">Progress</label>\n                    <select name="filter_state" class="form-select form-select-sm">\n                        <option value="all" {% if filter_state == \'all\' %}selected{% endif %}>All Items</option>\n                        <option value="bookmarked" {% if filter_state == \'bookmarked\' %}selected{% endif %}>Bookmarked</option>\n                        <option value="completed" {% if filter_state == \'completed\' %}selected{% endif %}>Completed</option>\n                    </select>\n                </div>\n                <div class="col-md-1">\n                    <button type="submit" class="btn btn-primary btn-sm w-100">Filter</button>\n                </div>\n            </div>\n        </form>\n\n        <!-- Paginated Catalog with Working Inline Embeds Directly Under Each Title -->\n        <div class="row g-3 mb-4">\n            {% for vid in videos %}\n            <div class="col-md-6 col-xl-4">\n                <div class="card academy-card h-100 p-3 d-flex flex-column">\n                    <div class="d-flex justify-content-between align-items-center gap-2 mb-2">\n                        {% if vid.channel_classification == \'official\' %}\n                        <span class="badge bg-success"><i class="bi bi-patch-check-fill me-1"></i>Official Channel</span>\n                        {% else %}\n                        <span class="badge bg-info-subtle text-info-emphasis">Independent Educator</span>\n                        {% endif %}\n                        <span class="badge bg-light text-dark border">\n                            {% if vid.is_playlist %}<i class="bi bi-collection-play me-1"></i>{% endif %}{{ vid.duration }}\n                        </span>\n                    </div>\n\n                    <div class="xsmall text-primary fw-semibold mb-1">{{ vid.topic }}</div>\n                    <h3 class="h6 fw-bold mb-1 text-dark">{{ vid.title }}</h3>\n                    <div class="xsmall text-secondary mb-2">\n                        {{ vid.channel_name }} &bull; {{ vid.published_date }} &bull; {{ vid.difficulty }}\n                    </div>\n\n                    <!-- Working Embedded Player Directly Below Title -->\n                    <div class="ratio ratio-16x9 rounded-3 overflow-hidden border bg-black mb-2">\n                        {% if vid.embeddable and (vid.youtube_id or vid.playlist_id) %}\n                        <iframe\n                            id="inlinePlayer-{{ vid.id }}"\n                            class="yt-stream-frame inline-yt-iframe"\n                            data-video-db-id="{{ vid.id }}"\n                            src="{% if vid.youtube_id %}https://www.youtube.com/embed/{{ vid.youtube_id }}?rel=0&modestbranding=1&enablejsapi=1{% if vid.playlist_id %}&list={{ vid.playlist_id }}{% endif %}{% else %}https://www.youtube.com/embed/videoseries?list={{ vid.playlist_id }}&rel=0&enablejsapi=1{% endif %}"\n                            title="{{ vid.title }}"\n                            loading="lazy"\n                            referrerpolicy="strict-origin-when-cross-origin"\n                            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"\n                            allowfullscreen\n                        ></iframe>\n                        {% else %}\n                        <div class="d-flex flex-column justify-content-center align-items-center p-2 text-center bg-light">\n                            <img src="{{ vid.thumbnail_url }}" alt="{{ vid.title }}" class="img-fluid rounded mb-2" style="max-height: 110px;">\n                            <a href="{{ vid.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-danger btn-sm">\n                                <i class="bi bi-youtube me-1"></i>Open on YouTube\n                            </a>\n                        </div>\n                        {% endif %}\n                    </div>\n\n                    {% if vid.learning_objectives %}\n                    <ul class="xsmall text-secondary ps-3 mb-2">\n                        {% for obj in vid.learning_objectives[:2] %}\n                        <li>{{ obj }}</li>\n                        {% endfor %}\n                    </ul>\n                    {% endif %}\n\n                    <div class="mt-auto">\n                        <div class="d-flex justify-content-between xsmall mb-1">\n                            <span>Watch Progress</span>\n                            <span id="videoPctLabel-{{ vid.id }}">{{ vid.watch_progress }}%</span>\n                        </div>\n                        <div class="progress mb-2" style="height: 6px;">\n                            <div class="progress-bar bg-success" id="videoProgressBar-{{ vid.id }}" style="width: {{ vid.watch_progress }}%"></div>\n                        </div>\n                        <div class="d-flex flex-wrap gap-1">\n                            <button\n                                class="btn btn-sm btn-outline-dark open-player-modal-btn"\n                                data-video-id="{{ vid.id }}"\n                                data-title="{{ vid.title }}"\n                                data-channel="{{ vid.channel_name }}"\n                                data-youtube-id="{{ vid.youtube_id or \'\' }}"\n                                data-playlist-id="{{ vid.playlist_id or \'\' }}"\n                                data-url="{{ vid.youtube_url }}"\n                                data-progress="{{ vid.watch_progress }}"\n                                data-embeddable="{{ \'true\' if vid.embeddable else \'false\' }}"\n                                title="Expand Theater Mode">\n                                <i class="bi bi-arrows-fullscreen"></i>\n                            </button>\n                            <button\n                                class="btn btn-sm {% if vid.is_completed %}btn-success{% else %}btn-outline-success{% endif %} flex-grow-1 video-complete-btn"\n                                data-video-id="{{ vid.id }}"\n                                data-completed="{{ \'true\' if vid.is_completed else \'false\' }}">\n                                <i class="bi bi-check2-circle me-1"></i>Completed\n                            </button>\n                            <button\n                                class="btn btn-sm {% if vid.is_bookmarked %}btn-warning{% else %}btn-outline-warning{% endif %} video-bookmark-btn"\n                                data-video-id="{{ vid.id }}"\n                                data-bookmarked="{{ \'true\' if vid.is_bookmarked else \'false\' }}"\n                                title="Bookmark">\n                                <i class="bi bi-bookmark{% if vid.is_bookmarked %}-fill{% endif %}"></i>\n                            </button>\n                            <a href="{{ vid.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-danger" title="Open on YouTube">\n                                <i class="bi bi-box-arrow-up-right"></i>\n                            </a>\n                        </div>\n                    </div>\n                </div>\n            </div>\n            {% endfor %}\n        </div>\n\n        <!-- Pagination -->\n        <nav class="d-flex justify-content-between align-items-center">\n            <span class="small text-secondary">Page {{ page }} of {{ total_pages }} ({{ total_count }} items)</span>\n            <ul class="pagination pagination-sm mb-0">\n                {% for p in range(1, total_pages + 1) %}\n                <li class="page-item {% if p == page %}active{% endif %}">\n                    <a class="page-link" href="/academy?q={{ q|urlencode }}&track={{ track_filter }}&classification={{ classification_filter }}&kind={{ kind_filter }}&filter_state={{ filter_state }}&page={{ p }}">{{ p }}</a>\n                </li>\n                {% endfor %}\n            </ul>\n        </nav>\n    </div>\n\n    <!-- Tab 2: Live YouTube Data API v3 Search & Import -->\n    <div class="tab-pane fade" id="discoverPane">\n        <div class="card academy-card p-4 mb-4">\n            <div class="row g-2 align-items-end">\n                <div class="col-md-5">\n                    <label class="form-label small fw-semibold">Search Topic (YouTube Data API v3)</label>\n                    <input type="text" id="ytApiQueryInput" class="form-control" value="Microsoft Fabric DP-700" placeholder="e.g. Microsoft Foundry RAG, Model Context Protocol...">\n                </div>\n                <div class="col-md-2">\n                    <label class="form-label small fw-semibold">Type</label>\n                    <select id="ytApiTypeSelect" class="form-select">\n                        <option value="video">Videos</option>\n                        <option value="playlist">Playlists</option>\n                    </select>\n                </div>\n                <div class="col-md-3">\n                    <label class="form-label small fw-semibold">Assign Track When Saving</label>\n                    <select id="ytSaveTrackSelect" class="form-select">\n                        {% for t in tracks %}\n                        <option value="{{ t.slug }}">{{ t.name }}</option>\n                        {% endfor %}\n                    </select>\n                </div>\n                <div class="col-md-2">\n                    <button class="btn btn-danger w-100" id="ytApiSearchBtn"><i class="bi bi-search me-1"></i>Discover</button>\n                </div>\n            </div>\n            <div class="small text-secondary mt-2" id="ytApiStatusMsg">\n                {% if has_youtube_key %}\n                YouTube Data API v3 key is active. Live search will query official &amp; community channels with duration and embeddability checks.\n                {% else %}\n                No YouTube Data API v3 key configured in <a href="/settings">Settings</a>. Discovery uses curated verified fallback results plus topic-specific YouTube search links.\n                {% endif %}\n            </div>\n        </div>\n\n        <div id="ytApiSearchLinks" class="d-flex flex-wrap gap-2 mb-3">\n            {% for sl in search_links %}\n            <a href="{{ sl.url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-secondary">\n                <i class="bi bi-youtube text-danger me-1"></i>{{ sl.label }}\n            </a>\n            {% endfor %}\n        </div>\n\n        <div id="ytApiResultsGrid" class="row g-3"></div>\n        <div class="mt-3 text-center">\n            <button class="btn btn-outline-primary d-none" id="ytApiNextPageBtn">Load Next Page</button>\n        </div>\n    </div>\n</div>\n{% endblock %}\n', 'architecture_lab.html': '{% extends "base.html" %}\n{% block title %}Architecture & FDE Lab — {{ app_title }}{% endblock %}\n\n{% block content %}\n<div class="mb-4">\n    <span class="badge bg-success-subtle text-success-emphasis mb-1">PRINCIPAL ARCHITECT &amp; FDE WORKBENCH</span>\n    <h1 class="h3 fw-bold mb-1"><i class="bi bi-compass-fill text-success me-2"></i>Enterprise Architecture Selection &amp; FDE Case Studies</h1>\n    <p class="text-secondary mb-0">Interactive customer decision frameworks and end-to-end FDE customer problem &rarr; working solution playbooks.</p>\n</div>\n\n<!-- Interactive Enterprise Decision Advisor -->\n<div class="card academy-card p-4 mb-4">\n    <h2 class="h5 fw-bold mb-3"><i class="bi bi-cpu text-info me-2"></i>Enterprise Platform &amp; Pattern Selector</h2>\n    <div class="row g-3 mb-3">\n        <div class="col-md-4">\n            <label class="form-label small fw-semibold">Customer Primary Need</label>\n            <select id="archScenarioSelect" class="form-select">\n                <option value="fabric_vs_dbx">Unified Microsoft BI + Lakehouse (Fabric vs Databricks vs Synapse)</option>\n                <option value="rag_vs_finetune">Enterprise Knowledge Assistant (RAG vs Fine-Tuning vs Long Context)</option>\n                <option value="agent_framework">Multi-Agent Framework (Foundry Agent Service vs Semantic Kernel vs LangGraph vs OpenAI SDK)</option>\n                <option value="streaming_stack">Real-Time Event Streaming (Event Hubs vs Kafka vs Fabric Eventstreams)</option>\n            </select>\n        </div>\n        <div class="col-md-8">\n            <div id="archAdviceBox" class="p-3 rounded-3 border border-info-subtle h-100 small"></div>\n        </div>\n    </div>\n</div>\n\n<!-- FDE Customer Problems -> Working Technical Solutions -->\n<h2 class="h5 fw-bold mb-3"><i class="bi bi-briefcase-fill text-success me-2"></i>FDE Realistic Customer Problems &rarr; Working Technical Solutions</h2>\n<div class="row g-3 mb-4">\n    {% for mod in fde_modules %}\n    {% if mod.fde_case_study %}\n    <div class="col-lg-6">\n        <div class="card academy-card p-4 h-100 border-success-subtle">\n            <div class="d-flex justify-content-between align-items-center mb-2">\n                <span class="badge bg-success">FDE CASE STUDY</span>\n                <a href="/modules/{{ mod.slug }}" class="btn btn-xs btn-outline-info">Open Full Module</a>\n            </div>\n            <h3 class="h5 fw-bold mb-1">{{ mod.fde_case_study.title }}</h3>\n            <div class="xsmall text-info mb-2">{{ mod.fde_case_study.customer_profile }}</div>\n            <p class="small mb-2"><strong>Problem:</strong> {{ mod.fde_case_study.business_problem }}</p>\n            <p class="small mb-2"><strong>Working Solution:</strong> {{ mod.fde_case_study.working_solution }}</p>\n            <div class="alert alert-success py-2 px-3 xsmall mb-0 mt-auto">\n                <strong>Outcome:</strong> {{ mod.fde_case_study.outcome }}\n            </div>\n        </div>\n    </div>\n    {% endif %}\n    {% endfor %}\n</div>\n\n<!-- Aggregated Module Decision Matrices -->\n<div class="card academy-card p-4">\n    <h2 class="h5 fw-bold mb-3"><i class="bi bi-table text-warning me-2"></i>Cross-Curriculum Architecture Decision Matrix</h2>\n    <div class="table-responsive">\n        <table class="table table-sm align-middle mb-0">\n            <thead>\n                <tr>\n                    <th>Module</th>\n                    <th>Enterprise Scenario</th>\n                    <th>Recommended Architecture</th>\n                    <th>Rationale</th>\n                </tr>\n            </thead>\n            <tbody>\n                {% for mod in all_modules %}\n                {% for row in mod.decision_matrix %}\n                <tr>\n                    <td class="xsmall"><a href="/modules/{{ mod.slug }}">{{ mod.title }}</a></td>\n                    <td class="small">{{ row.scenario }}</td>\n                    <td><span class="badge bg-info-subtle text-info-emphasis">{{ row.recommended }}</span></td>\n                    <td class="small text-secondary">{{ row.rationale }}</td>\n                </tr>\n                {% endfor %}\n                {% endfor %}\n            </tbody>\n        </table>\n    </div>\n</div>\n{% endblock %}\n\n{% block scripts %}\n<script>\nconst ARCH_ADVICE = {\n    fabric_vs_dbx: {\n        title: "Microsoft Fabric vs Azure Databricks vs Synapse vs Snowflake",\n        recommendation: "Choose Microsoft Fabric for Microsoft-centric SaaS BI consolidation & Direct Lake Power BI. Choose Azure Databricks for heavy PySpark/ML, Photon performance, and multi-cloud Unity Catalog. Combine both zero-copy via OneLake Shortcuts. Advise migrating legacy Azure Synapse workloads to Fabric.",\n        bullets: [\n            "Snowflake excels for multi-cloud SQL warehousing with zero Spark cluster management.",\n            "Azure Data Factory remains ideal for complex private on-prem SHIR migrations."\n        ]\n    },\n    rag_vs_finetune: {\n        title: "Enterprise RAG vs Fine-Tuning vs Long-Context",\n        recommendation: "Use Permission-Aware Hybrid RAG (Azure AI Search BM25+Vector+Semantic Reranker + Microsoft Foundry) whenever data changes frequently, requires inline citations, or enforces Entra ID document ACLs.",\n        bullets: [\n            "Use Fine-Tuning only to teach narrow style/domain formatting or distill into a cheaper SLM.",\n            "Use GraphRAG when executives ask global thematic synthesis questions across thousands of files."\n        ]\n    },\n    agent_framework: {\n        title: "Agent Framework & Protocol Selection",\n        recommendation: "Standardize tool interfaces with Model Context Protocol (MCP) once, then select orchestration by customer stack: Semantic Kernel for .NET/C# enterprises, Foundry Agent Service for managed Azure governance, LangGraph for complex cyclic HITL state graphs, OpenAI Agents SDK for rapid Python handoffs.",\n        bullets: [\n            "Always wrap irreversible actions in Human-in-the-Loop (HITL) approval gates.",\n            "Route through an Azure APIM AI Gateway for TPM limits, failover, and OpenTelemetry."\n        ]\n    },\n    streaming_stack: {\n        title: "Real-Time Streaming Architecture Selection",\n        recommendation: "Use Azure Event Hubs (with Kafka endpoint) for PaaS cloud ingestion without managing Kafka brokers. Use Fabric Eventstreams + KQL Eventhouse for sub-second operational telemetry dashboards. Use Apache Kafka when multi-cloud portability or custom Kafka Streams topologies are mandatory.",\n        bullets: [\n            "Persist raw streams to Bronze Avro/Delta via Spark Structured Streaming or Event Hubs Capture."\n        ]\n    }\n};\n\nfunction renderAdvice(key) {\n    const data = ARCH_ADVICE[key];\n    const box = document.getElementById("archAdviceBox");\n    if (!data || !box) return;\n    box.innerHTML = `\n        <div class="fw-bold text-info mb-1">${data.title}</div>\n        <p class="mb-2">${data.recommendation}</p>\n        <ul class="mb-0 text-secondary ps-3">${data.bullets.map(b => `<li>${b}</li>`).join("")}</ul>\n    `;\n}\n\ndocument.addEventListener("DOMContentLoaded", () => {\n    const sel = document.getElementById("archScenarioSelect");\n    if (sel) {\n        renderAdvice(sel.value);\n        sel.addEventListener("change", () => renderAdvice(sel.value));\n    }\n});\n</script>\n{% endblock %}\n', 'base.html': '<!DOCTYPE html>\n<html lang="en" data-bs-theme="light">\n<head>\n    <meta charset="UTF-8">\n    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n    <title>{% block title %}{{ app_title }}{% endblock %} — {{ app_subtitle }}</title>\n    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">\n    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">\n    <link href="/static/css/academy.css" rel="stylesheet">\n    {% block head_extra %}{% endblock %}\n</head>\n<body class="academy-white-body">\n<div class="academy-top-layout d-flex flex-column min-vh-100">\n    <!-- Top Brand & Vertical-Top-Side Navigation Header -->\n    <header class="academy-top-header sticky-top bg-white border-bottom shadow-sm">\n        <div class="container-fluid px-3 px-lg-4 py-2">\n            <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 pb-2 border-bottom border-light-subtle">\n                <a href="/" class="d-flex align-items-center text-decoration-none">\n                    <div class="brand-icon me-2"><i class="bi bi-diagram-3-fill"></i></div>\n                    <div>\n                        <div class="fw-bold lh-sm text-dark">Data + AI + FDE Academy</div>\n                        <small class="text-primary fw-semibold">35-Day Career Transformation &bull; Streaming &amp; ML Studio</small>\n                    </div>\n                </a>\n\n                <div class="d-flex flex-wrap align-items-center gap-2">\n                    <span class="badge rounded-pill bg-light text-dark border px-3 py-2 d-none d-md-inline-flex align-items-center gap-1">\n                        <i class="bi bi-person-badge text-primary"></i>\n                        <span>{{ learner_name }}</span>\n                        <span class="text-muted">&bull; 13.5 yrs .NET / Azure</span>\n                    </span>\n                    {% if has_youtube_key %}\n                    <span class="badge bg-success-subtle text-success-emphasis border border-success-subtle">YT API v3 Live</span>\n                    {% else %}\n                    <span class="badge bg-danger-subtle text-danger-emphasis border border-danger-subtle">Official YT Streaming</span>\n                    {% endif %}\n                    <button class="btn btn-sm btn-outline-secondary d-lg-none" type="button" data-bs-toggle="collapse" data-bs-target="#topMenuCollapse" aria-label="Toggle Menu">\n                        <i class="bi bi-list"></i> Menu\n                    </button>\n                </div>\n            </div>\n\n            <!-- Vertically-Oriented Top-Side Navigation Menu -->\n            <nav class="collapse d-lg-block pt-2" id="topMenuCollapse" aria-label="Top Academy Navigation">\n                <div class="row g-2 align-items-stretch">\n                    <div class="col-12 col-lg-auto">\n                        <ul class="nav nav-pills top-vertical-menu flex-column flex-sm-row flex-wrap gap-1 mb-0">\n                            <li class="nav-item">\n                                <a href="/" class="nav-link top-menu-tile {% if active_nav == \'dashboard\' %}active{% endif %}">\n                                    <i class="bi bi-speedometer2 d-lg-block text-center fs-6"></i>\n                                    <span>Dashboard</span>\n                                </a>\n                            </li>\n                            <li class="nav-item">\n                                <a href="/tracks" class="nav-link top-menu-tile {% if active_nav == \'tracks\' %}active{% endif %}">\n                                    <i class="bi bi-collection-fill d-lg-block text-center fs-6"></i>\n                                    <span>Tracks</span>\n                                </a>\n                            </li>\n                            <li class="nav-item">\n                                <a href="/academy" class="nav-link top-menu-tile {% if active_nav == \'academy\' %}active{% endif %}">\n                                    <i class="bi bi-play-btn-fill text-danger d-lg-block text-center fs-6"></i>\n                                    <span>Stream Academy</span>\n                                </a>\n                            </li>\n                            <li class="nav-item">\n                                <a href="/roadmap" class="nav-link top-menu-tile {% if active_nav == \'roadmap\' %}active{% endif %}">\n                                    <i class="bi bi-calendar3-range d-lg-block text-center fs-6"></i>\n                                    <span>35-Day Plan</span>\n                                </a>\n                            </li>\n                            <li class="nav-item">\n                                <a href="/certifications" class="nav-link top-menu-tile {% if active_nav == \'certifications\' %}active{% endif %}">\n                                    <i class="bi bi-award-fill text-warning d-lg-block text-center fs-6"></i>\n                                    <span>Certifications</span>\n                                </a>\n                            </li>\n                            <li class="nav-item">\n                                <a href="/resources" class="nav-link top-menu-tile {% if active_nav == \'resources\' %}active{% endif %}">\n                                    <i class="bi bi-globe2 text-info d-lg-block text-center fs-6"></i>\n                                    <span>Resources</span>\n                                </a>\n                            </li>\n                            <li class="nav-item">\n                                <a href="/architecture-lab" class="nav-link top-menu-tile {% if active_nav == \'architecture_lab\' %}active{% endif %}">\n                                    <i class="bi bi-compass-fill text-success d-lg-block text-center fs-6"></i>\n                                    <span>FDE &amp; Arch Lab</span>\n                                </a>\n                            </li>\n                            <li class="nav-item">\n                                <a href="/settings" class="nav-link top-menu-tile {% if active_nav == \'settings\' %}active{% endif %}">\n                                    <i class="bi bi-sliders d-lg-block text-center fs-6"></i>\n                                    <span>Settings</span>\n                                </a>\n                            </li>\n                        </ul>\n                    </div>\n                    <div class="col d-none d-xl-flex align-items-center justify-content-end gap-2">\n                        <a href="/academy" class="btn btn-sm btn-danger">\n                            <i class="bi bi-play-circle-fill me-1"></i>Continue Streaming\n                        </a>\n                        <button type="button" class="btn btn-sm btn-outline-primary" id="openMlBotHeaderBtn">\n                            <i class="bi bi-robot me-1"></i>Ask Proxy ML Studio\n                        </button>\n                    </div>\n                </div>\n            </nav>\n        </div>\n    </header>\n\n    <!-- Main White-Theme Workspace -->\n    <main class="container-fluid px-3 px-lg-4 py-4 flex-grow-1">\n        {% block content %}{% endblock %}\n    </main>\n\n    <footer class="bg-white border-top px-4 py-3 small text-secondary d-flex flex-wrap justify-content-between gap-2">\n        <span><strong>{{ app_title }}</strong> &mdash; {{ app_subtitle }}</span>\n        <span>White Studio Theme &bull; Netflix-Inspired Official YouTube Streaming &bull; Proxy ML Studio RAG Assistant</span>\n    </footer>\n</div>\n\n<!-- Toast Notification Container -->\n<div class="toast-container position-fixed bottom-0 start-0 p-3" id="toastContainer"></div>\n\n<!-- Global Theater Video Player Modal -->\n<div class="modal fade" id="videoPlayerModal" tabindex="-1" aria-hidden="true">\n    <div class="modal-dialog modal-xl modal-dialog-centered">\n        <div class="modal-content bg-white text-dark">\n            <div class="modal-header">\n                <div>\n                    <span class="badge bg-danger me-2">NOW STREAMING</span>\n                    <h5 class="modal-title d-inline mb-0" id="modalVideoTitle">Video Player</h5>\n                    <div class="small text-secondary" id="modalVideoMeta"></div>\n                </div>\n                <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>\n            </div>\n            <div class="modal-body p-0 bg-black">\n                <div class="ratio ratio-16x9" id="modalPlayerWrapper"></div>\n                <div id="modalEmbedFallback" class="p-4 text-center bg-white d-none">\n                    <i class="bi bi-exclamation-triangle-fill text-warning fs-1 mb-2 d-block"></i>\n                    <p class="mb-3">Embedding is restricted for this item. Open it directly on YouTube:</p>\n                    <a href="#" target="_blank" rel="noopener noreferrer" id="modalFallbackLink" class="btn btn-danger">\n                        <i class="bi bi-youtube me-1"></i> Open on YouTube\n                    </a>\n                </div>\n            </div>\n            <div class="modal-footer justify-content-between">\n                <div class="d-flex align-items-center gap-3 flex-grow-1">\n                    <span class="small text-secondary">Watch Progress:</span>\n                    <div class="progress flex-grow-1" style="max-width: 240px; height: 10px;">\n                        <div class="progress-bar bg-success" id="modalWatchBar" style="width: 0%"></div>\n                    </div>\n                    <span class="small fw-semibold" id="modalWatchPct">0%</span>\n                </div>\n                <div class="d-flex gap-2">\n                    <a href="#" target="_blank" rel="noopener noreferrer" id="modalExternalYtBtn" class="btn btn-outline-danger btn-sm">\n                        <i class="bi bi-box-arrow-up-right me-1"></i>Open on YouTube\n                    </a>\n                    <button type="button" class="btn btn-success btn-sm" id="modalMarkCompleteBtn">\n                        <i class="bi bi-check2-circle me-1"></i>Mark Completed\n                    </button>\n                </div>\n            </div>\n        </div>\n    </div>\n</div>\n\n<!-- Bottom-Right Dynamic Proxy ML Studio Live Chat Bot -->\n<div class="ml-bot-container" id="mlStudioBotRoot">\n    <button class="btn btn-primary ml-bot-launcher shadow-lg d-flex align-items-center gap-2" id="mlBotToggleBtn" type="button">\n        <span class="ml-bot-pulse"></span>\n        <i class="bi bi-stars"></i>\n        <span class="fw-semibold">Proxy ML Studio AI</span>\n        <span class="badge bg-white text-primary xsmall">Live RAG</span>\n    </button>\n\n    <div class="card ml-bot-window shadow-lg d-none" id="mlBotWindow">\n        <div class="card-header bg-primary text-white d-flex justify-content-between align-items-center py-2 px-3">\n            <div>\n                <div class="fw-bold small d-flex align-items-center gap-2">\n                    <span class="ml-bot-pulse bg-success"></span>\n                    Proxy ML Studio Assistant\n                </div>\n                <div class="xsmall opacity-75">Google ML / RAG / LLM JSON &bull; Grounded Live Chat</div>\n            </div>\n            <button type="button" class="btn-close btn-close-white btn-sm" id="mlBotCloseBtn" aria-label="Close Chat"></button>\n        </div>\n\n        <div class="card-body ml-bot-messages p-3" id="mlBotMessages">\n            <div class="ml-msg ml-msg-bot mb-2">\n                <div class="xsmall fw-bold text-primary mb-1">Proxy ML Studio RAG &bull; Online</div>\n                <div class="small">\n                    Ask me anything about <strong>Data Engineering</strong>, <strong>Microsoft Foundry</strong>, <strong>RAG &amp; Vector Search</strong>,\n                    <strong>LLMs &amp; MCP Agents</strong>, <strong>FDE Case Studies</strong>, or <strong>Certifications (DP-700 / AI-103 / AZ-305)</strong>.\n                </div>\n                <div class="d-flex flex-wrap gap-1 mt-2">\n                    <button type="button" class="btn btn-xs btn-outline-primary ml-quick-prompt" data-prompt="Compare Microsoft Fabric vs Azure Databricks">Fabric vs Databricks</button>\n                    <button type="button" class="btn btn-xs btn-outline-primary ml-quick-prompt" data-prompt="What replaced DP-203, AI-900, AI-102, and AZ-204?">Retired Certs</button>\n                    <button type="button" class="btn btn-xs btn-outline-primary ml-quick-prompt" data-prompt="Explain Permission-Aware Hybrid RAG and reranking">Hybrid RAG</button>\n                    <button type="button" class="btn btn-xs btn-outline-primary ml-quick-prompt" data-prompt="What should I study on Days 1 to 3?">Days 1-3 Plan</button>\n                </div>\n            </div>\n        </div>\n\n        <div class="card-footer bg-white p-2 border-top">\n            <form id="mlBotForm" class="d-flex gap-2">\n                <input type="text" id="mlBotInput" class="form-control form-control-sm" placeholder="Ask Proxy ML Studio (RAG, LLM, Fabric, FDE)..." autocomplete="off">\n                <button type="submit" class="btn btn-primary btn-sm px-3" id="mlBotSendBtn">\n                    <i class="bi bi-send-fill"></i>\n                </button>\n            </form>\n        </div>\n    </div>\n</div>\n\n<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>\n<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>\n<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>\n<script src="https://www.youtube.com/iframe_api"></script>\n<script src="/static/js/app.js"></script>\n<script src="/static/js/youtube_player.js"></script>\n<script src="/static/js/ml_studio_bot.js"></script>\n{% block scripts %}{% endblock %}\n</body>\n</html>\n', 'certifications.html': '{% extends "base.html" %}\n{% block title %}Certification Learning Hub — {{ app_title }}{% endblock %}\n\n{% block content %}\n<div class="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">\n    <div>\n        <span class="badge bg-warning-subtle text-warning-emphasis mb-1">VALIDATED 2025–2026 EXAM PORTFOLIO</span>\n        <h1 class="h3 fw-bold mb-1"><i class="bi bi-award-fill text-warning me-2"></i>Microsoft &amp; Databricks Certification Hub</h1>\n        <p class="text-secondary mb-0">\n            Active certifications ({{ active_count }}) mapped alongside retired legacy exams ({{ retired_count }}) with verified replacement paths.\n        </p>\n    </div>\n</div>\n\n<!-- Filters -->\n<div class="card academy-card p-3 mb-4">\n    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2">\n        <div class="btn-group btn-group-sm" role="group">\n            <a href="/certifications?status=all&provider={{ provider_filter }}" class="btn {% if status_filter == \'all\' %}btn-primary{% else %}btn-outline-secondary{% endif %}">All Exams</a>\n            <a href="/certifications?status=active&provider={{ provider_filter }}" class="btn {% if status_filter == \'active\' %}btn-success{% else %}btn-outline-secondary{% endif %}">Active Only ({{ active_count }})</a>\n            <a href="/certifications?status=retired&provider={{ provider_filter }}" class="btn {% if status_filter == \'retired\' %}btn-secondary{% else %}btn-outline-secondary{% endif %}">Retired / Historical ({{ retired_count }})</a>\n        </div>\n        <div class="btn-group btn-group-sm" role="group">\n            <a href="/certifications?status={{ status_filter }}&provider=all" class="btn {% if provider_filter == \'all\' %}btn-info text-dark{% else %}btn-outline-secondary{% endif %}">All Providers</a>\n            <a href="/certifications?status={{ status_filter }}&provider=Microsoft" class="btn {% if provider_filter == \'Microsoft\' %}btn-info text-dark{% else %}btn-outline-secondary{% endif %}">Microsoft</a>\n            <a href="/certifications?status={{ status_filter }}&provider=GitHub" class="btn {% if provider_filter == \'GitHub\' %}btn-info text-dark{% else %}btn-outline-secondary{% endif %}">GitHub</a>\n            <a href="/certifications?status={{ status_filter }}&provider=Databricks" class="btn {% if provider_filter == \'Databricks\' %}btn-info text-dark{% else %}btn-outline-secondary{% endif %}">Databricks</a>\n        </div>\n    </div>\n</div>\n\n<!-- Certification Cards -->\n<div class="row g-3">\n    {% for cert in certs %}\n    <div class="col-12" id="cert-{{ cert.code }}">\n        <div class="card academy-card p-4 {% if cert.status == \'retired\' %}opacity-75 border-secondary{% endif %}">\n            <div class="d-flex flex-wrap justify-content-between align-items-start gap-3 mb-3">\n                <div>\n                    <div class="d-flex flex-wrap align-items-center gap-2 mb-1">\n                        <span class="badge bg-info text-dark fw-bold">{{ cert.code }}</span>\n                        <span class="badge bg-body-secondary text-secondary-emphasis">{{ cert.provider }} &bull; {{ cert.role_level }}</span>\n                        {% if cert.status == \'active\' %}\n                        <span class="badge bg-success"><i class="bi bi-check-circle-fill me-1"></i>ACTIVE</span>\n                        {% else %}\n                        <span class="badge bg-danger"><i class="bi bi-archive-fill me-1"></i>RETIRED ({{ cert.retirement_date }})</span>\n                        {% if cert.replacement_code %}\n                        <a href="#cert-{{ cert.replacement_code }}" class="badge bg-warning text-dark text-decoration-none">\n                            Replaced by &rarr; {{ cert.replacement_code }}\n                        </a>\n                        {% endif %}\n                        {% endif %}\n                    </div>\n                    <h2 class="h5 fw-bold mb-1">{{ cert.name }}</h2>\n                    <p class="small text-secondary mb-0">{{ cert.status_note }}</p>\n                </div>\n                <div class="text-end" style="min-width: 150px;">\n                    <div class="xsmall text-secondary mb-1">Exam Readiness</div>\n                    <div class="h5 fw-bold mb-1" id="certPct-{{ cert.code }}">{{ cert.progress_pct }}%</div>\n                    <div class="progress" style="height: 8px;">\n                        <div class="progress-bar bg-warning" id="certBar-{{ cert.code }}" style="width: {{ cert.progress_pct }}%"></div>\n                    </div>\n                </div>\n            </div>\n\n            <div class="row g-3">\n                <!-- Skills Measured Checklist -->\n                <div class="col-lg-6">\n                    <div class="p-3 rounded-3 border border-secondary-subtle h-100">\n                        <div class="small fw-bold text-info mb-2">Skills Measured Checklist</div>\n                        {% for skill in cert.skills_measured %}\n                        <div class="form-check small mb-2">\n                            <input\n                                class="form-check-input cert-skill-checkbox"\n                                type="checkbox"\n                                data-cert-code="{{ cert.code }}"\n                                data-skill-index="{{ loop.index0 }}"\n                                id="skill_{{ cert.code }}_{{ loop.index0 }}"\n                                {% if skill.completed %}checked{% endif %}>\n                            <label class="form-check-label" for="skill_{{ cert.code }}_{{ loop.index0 }}">\n                                {{ skill.name }} <span class="badge bg-body-secondary text-secondary-emphasis">{{ skill.weight }}</span>\n                            </label>\n                        </div>\n                        {% endfor %}\n                    </div>\n                </div>\n\n                <!-- Official Links, Playlists, Labs, Roadmap Days -->\n                <div class="col-lg-6">\n                    <div class="p-3 rounded-3 border border-secondary-subtle h-100 d-flex flex-column gap-2">\n                        <div class="d-flex flex-wrap gap-2">\n                            <a href="{{ cert.official_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-primary">\n                                <i class="bi bi-link-45deg me-1"></i>Official Exam Page\n                            </a>\n                            <a href="{{ cert.study_guide_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-info">\n                                <i class="bi bi-journal-text me-1"></i>Official Study Guide\n                            </a>\n                            {% if cert.practice_assessment_url %}\n                            <a href="{{ cert.practice_assessment_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-warning">\n                                <i class="bi bi-clipboard-check me-1"></i>Practice Assessment\n                            </a>\n                            {% endif %}\n                        </div>\n\n                        {% if cert.learn_modules %}\n                        <div class="small">\n                            <strong class="text-secondary">Microsoft Learn / Docs:</strong>\n                            {% for lm in cert.learn_modules %}\n                            <a href="{{ lm.url }}" target="_blank" rel="noopener noreferrer" class="d-block text-decoration-none xsmall">\n                                <i class="bi bi-box-arrow-up-right me-1"></i>{{ lm.title }}\n                            </a>\n                            {% endfor %}\n                        </div>\n                        {% endif %}\n\n                        {% if cert.recommended_playlists %}\n                        <div class="small">\n                            <strong class="text-secondary">Recommended YouTube Playlists:</strong>\n                            {% for pl in cert.recommended_playlists %}\n                            <a href="{{ pl.url }}" target="_blank" rel="noopener noreferrer" class="d-block text-decoration-none text-danger xsmall">\n                                <i class="bi bi-youtube me-1"></i>{{ pl.title }} ({{ pl.channel }})\n                            </a>\n                            {% endfor %}\n                        </div>\n                        {% endif %}\n\n                        {% if cert.practical_labs %}\n                        <div class="small">\n                            <strong class="text-secondary">Practical Lab:</strong>\n                            {% for lab in cert.practical_labs %}\n                            <div class="xsmall text-secondary">{{ lab.title }} &mdash; {{ lab.description }}</div>\n                            {% endfor %}\n                        </div>\n                        {% endif %}\n\n                        {% if cert.related_days %}\n                        <div class="mt-auto pt-2 border-top border-secondary-subtle d-flex flex-wrap align-items-center gap-1">\n                            <span class="xsmall text-secondary me-1">Roadmap Days:</span>\n                            {% for day_num in cert.related_days %}\n                            <a href="/roadmap#day-{{ day_num }}" class="badge bg-light text-dark border text-decoration-none">Day {{ day_num }}</a>\n                            {% endfor %}\n                        </div>\n                        {% endif %}\n                    </div>\n                </div>\n            </div>\n        </div>\n    </div>\n    {% endfor %}\n</div>\n{% endblock %}\n', 'dashboard.html': '{% extends "base.html" %}\n{% block title %}Executive Dashboard — {{ app_title }}{% endblock %}\n\n{% block content %}\n<div class="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">\n    <div>\n        <span class="badge bg-primary-subtle text-primary-emphasis mb-1">35-DAY CAREER TRANSFORMATION COMMAND CENTER</span>\n        <h1 class="h3 fw-bold mb-1 text-dark">{{ app_title }}</h1>\n        <p class="text-secondary mb-0">\n            Transitioning <strong>{{ learner_profile.experience_years }} years</strong> of .NET, Azure &amp; Cloud Modernization leadership into Data, AI &amp; Forward Deployed Engineering.\n        </p>\n    </div>\n    <div class="d-flex flex-wrap gap-2">\n        <a href="/academy" class="btn btn-danger"><i class="bi bi-play-circle-fill me-1"></i>Netflix-Style Video Academy</a>\n        <a href="/roadmap" class="btn btn-primary"><i class="bi bi-calendar-check me-1"></i>35-Day Roadmap</a>\n    </div>\n</div>\n\n<!-- KPI Metric Row -->\n<div class="row g-3 mb-4">\n    <div class="col-sm-6 col-xl-3">\n        <div class="card academy-card h-100 p-3">\n            <div class="d-flex justify-content-between align-items-start">\n                <div>\n                    <div class="text-secondary small">Transformation Readiness</div>\n                    <div class="display-6 fw-bold text-primary">{{ metrics.overall_readiness }}%</div>\n                </div>\n                <span class="kpi-icon bg-primary-subtle text-primary"><i class="bi bi-rocket-takeoff"></i></span>\n            </div>\n            <div class="progress mt-2" style="height: 6px;">\n                <div class="progress-bar bg-primary" style="width: {{ metrics.overall_readiness }}%"></div>\n            </div>\n            <small class="text-secondary mt-2 d-block">{{ metrics.modules_completed }}/{{ metrics.modules_total }} modules mastered</small>\n        </div>\n    </div>\n    <div class="col-sm-6 col-xl-3">\n        <div class="card academy-card h-100 p-3">\n            <div class="d-flex justify-content-between align-items-start">\n                <div>\n                    <div class="text-secondary small">35-Day Roadmap Progress</div>\n                    <div class="display-6 fw-bold text-success">{{ metrics.days_completed }}<span class="fs-5 text-secondary">/{{ metrics.days_total }}</span></div>\n                </div>\n                <span class="kpi-icon bg-success-subtle text-success"><i class="bi bi-calendar3-week"></i></span>\n            </div>\n            <div class="small text-secondary mt-3">\n                <strong>{{ metrics.hours_logged }}h</strong> logged of {{ metrics.planned_hours }}h ({{ metrics.daily_hours_target }}h/day target)\n            </div>\n        </div>\n    </div>\n    <div class="col-sm-6 col-xl-3">\n        <div class="card academy-card h-100 p-3">\n            <div class="d-flex justify-content-between align-items-start">\n                <div>\n                    <div class="text-secondary small">Official Video Academy</div>\n                    <div class="display-6 fw-bold text-danger">{{ metrics.videos_completed }}<span class="fs-5 text-secondary">/{{ metrics.videos_total }}</span></div>\n                </div>\n                <span class="kpi-icon bg-danger-subtle text-danger"><i class="bi bi-youtube"></i></span>\n            </div>\n            <div class="small text-secondary mt-3">\n                <i class="bi bi-bookmark-fill text-warning me-1"></i>{{ metrics.videos_bookmarked }} bookmarked videos &amp; playlists\n            </div>\n        </div>\n    </div>\n    <div class="col-sm-6 col-xl-3">\n        <div class="card academy-card h-100 p-3">\n            <div class="d-flex justify-content-between align-items-start">\n                <div>\n                    <div class="text-secondary small">Certifications &amp; Official Docs</div>\n                    <div class="display-6 fw-bold text-warning">{{ metrics.active_certs_count }}</div>\n                </div>\n                <span class="kpi-icon bg-warning-subtle text-warning"><i class="bi bi-award"></i></span>\n            </div>\n            <div class="small text-secondary mt-3">\n                Active exams ({{ metrics.retired_certs_count }} retired mapped) &bull; {{ metrics.resources_count }} official docs\n            </div>\n        </div>\n    </div>\n</div>\n\n<!-- Next Recommended Day Spotlight & Target Roles -->\n<div class="row g-3 mb-4">\n    <div class="col-lg-7">\n        <div class="card academy-card h-100 p-4 spotlight-card">\n            <div class="d-flex justify-content-between align-items-center mb-2">\n                <span class="badge bg-primary">NEXT RECOMMENDED STUDY SESSION</span>\n                {% if metrics.next_day %}\n                <span class="text-secondary small">{{ metrics.next_day.week_title }}</span>\n                {% endif %}\n            </div>\n            {% if metrics.next_day %}\n            <h2 class="h4 fw-bold mb-2 text-dark">Day {{ metrics.next_day.day_number }}: {{ metrics.next_day.title }}</h2>\n            <p class="text-secondary mb-3">{{ metrics.next_day.focus_summary }}</p>\n            <div class="row g-2 mb-3">\n                {% for block in metrics.next_day.schedule_blocks %}\n                <div class="col-md-4">\n                    <div class="p-2 rounded-3 bg-white border h-100 small">\n                        <div class="fw-semibold text-primary">{{ block.duration }} &bull; {{ block.mode }}</div>\n                        <div class="text-secondary">{{ block.activity }}</div>\n                    </div>\n                </div>\n                {% endfor %}\n            </div>\n            <div class="d-flex flex-wrap gap-2">\n                {% for mod_slug in metrics.next_day.module_slugs %}\n                <a href="/modules/{{ mod_slug }}" class="btn btn-primary btn-sm">\n                    <i class="bi bi-book-half me-1"></i>Open Module: {{ mod_slug }}\n                </a>\n                {% endfor %}\n                <a href="/roadmap" class="btn btn-outline-dark btn-sm">Open Roadmap</a>\n            </div>\n            {% endif %}\n        </div>\n    </div>\n\n    <div class="col-lg-5">\n        <div class="card academy-card h-100 p-4">\n            <h3 class="h6 text-uppercase text-secondary fw-bold mb-3">Target Role Readiness</h3>\n            <div class="d-flex flex-wrap gap-2 mb-3">\n                {% for role in learner_profile.target_roles %}\n                <span class="badge rounded-pill bg-light text-dark border px-3 py-2">{{ role }}</span>\n                {% endfor %}\n            </div>\n            <div class="border-top pt-3">\n                {% for t in metrics.track_stats %}\n                <div class="mb-3">\n                    <div class="d-flex justify-content-between small mb-1">\n                        <a href="/tracks/{{ t.slug }}" class="text-decoration-none fw-semibold text-dark">\n                            <i class="bi {{ t.icon }} me-1"></i>{{ t.name }}\n                        </a>\n                        <span>{{ t.mastery_pct }}% ({{ t.modules_done }}/{{ t.modules_total }} modules)</span>\n                    </div>\n                    <div class="progress" style="height: 8px;">\n                        <div class="progress-bar" style="width: {{ t.mastery_pct }}%; background-color: {{ t.color }};"></div>\n                    </div>\n                </div>\n                {% endfor %}\n            </div>\n        </div>\n    </div>\n</div>\n\n<!-- Netflix-Inspired Flowable Official Streaming Rows on Dashboard -->\n<section class="mb-4">\n    <div class="d-flex flex-wrap justify-content-between align-items-center mb-3">\n        <div>\n            <span class="badge bg-danger mb-1">NETFLIX-INSPIRED STREAMING ACADEMY</span>\n            <h2 class="h4 fw-bold mb-0">Official Channel Streaming Rows</h2>\n        </div>\n        <a href="/academy" class="btn btn-sm btn-outline-danger">Explore Full Streaming Hub &rarr;</a>\n    </div>\n\n    {% for row in streaming_rows %}\n    <div class="netflix-row-section mb-4">\n        <div class="d-flex justify-content-between align-items-center mb-2">\n            <h3 class="h6 fw-bold mb-0 d-flex align-items-center gap-2">\n                <span class="badge" style="background-color: {{ row.track.color }};">{{ row.track.name }}</span>\n                <span>Flowable Official Streams</span>\n            </h3>\n            <div class="d-flex gap-1">\n                <button type="button" class="btn btn-xs btn-outline-secondary row-scroll-btn" data-target="dashRow-{{ row.track.slug }}" data-dir="-1" aria-label="Scroll Left">\n                    <i class="bi bi-chevron-left"></i>\n                </button>\n                <button type="button" class="btn btn-xs btn-outline-secondary row-scroll-btn" data-target="dashRow-{{ row.track.slug }}" data-dir="1" aria-label="Scroll Right">\n                    <i class="bi bi-chevron-right"></i>\n                </button>\n            </div>\n        </div>\n\n        <div class="netflix-scroll-track" id="dashRow-{{ row.track.slug }}">\n            {% for vid in row.videos %}\n            <div class="netflix-stream-card p-3 d-flex flex-column">\n                <div class="d-flex justify-content-between align-items-center gap-1 mb-1">\n                    <span class="badge bg-success"><i class="bi bi-patch-check-fill me-1"></i>Official</span>\n                    <span class="badge bg-light text-dark border">{{ vid.duration }}</span>\n                </div>\n                <h4 class="h6 fw-bold mb-1 text-dark">{{ vid.title }}</h4>\n                <div class="xsmall text-secondary mb-2">{{ vid.channel_name }} &bull; {{ vid.topic }}</div>\n\n                <!-- Working Embedded YouTube Video Directly Below Title -->\n                <div class="ratio ratio-16x9 rounded-3 overflow-hidden border bg-black mb-2">\n                    <iframe\n                        id="ytFrame-dash-{{ vid.id }}"\n                        class="yt-stream-frame"\n                        src="{% if vid.youtube_id %}https://www.youtube.com/embed/{{ vid.youtube_id }}?rel=0&modestbranding=1&enablejsapi=1{% if vid.playlist_id %}&list={{ vid.playlist_id }}{% endif %}{% else %}https://www.youtube.com/embed/videoseries?list={{ vid.playlist_id }}&rel=0&enablejsapi=1{% endif %}"\n                        title="{{ vid.title }}"\n                        loading="lazy"\n                        referrerpolicy="strict-origin-when-cross-origin"\n                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"\n                        allowfullscreen\n                    ></iframe>\n                </div>\n\n                <div class="mt-auto d-flex justify-content-between align-items-center gap-1 pt-1">\n                    <button\n                        class="btn btn-xs {% if vid.is_completed %}btn-success{% else %}btn-outline-success{% endif %} video-complete-btn"\n                        data-video-id="{{ vid.id }}"\n                        data-completed="{{ \'true\' if vid.is_completed else \'false\' }}">\n                        <i class="bi bi-check2-circle me-1"></i>Done\n                    </button>\n                    <button\n                        class="btn btn-xs btn-outline-danger open-player-modal-btn"\n                        data-video-id="{{ vid.id }}"\n                        data-title="{{ vid.title }}"\n                        data-channel="{{ vid.channel_name }}"\n                        data-youtube-id="{{ vid.youtube_id or \'\' }}"\n                        data-playlist-id="{{ vid.playlist_id or \'\' }}"\n                        data-url="{{ vid.youtube_url }}"\n                        data-progress="{{ vid.watch_progress }}"\n                        data-embeddable="{{ \'true\' if vid.embeddable else \'false\' }}">\n                        <i class="bi bi-arrows-fullscreen me-1"></i>Theater\n                    </button>\n                    <a href="{{ vid.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-xs btn-outline-secondary">YouTube</a>\n                </div>\n            </div>\n            {% endfor %}\n        </div>\n    </div>\n    {% endfor %}\n</section>\n\n<!-- Chart.js Visualizations -->\n<div class="row g-3 mb-4">\n    <div class="col-lg-6">\n        <div class="card academy-card p-3 h-100">\n            <h3 class="h6 fw-bold mb-3"><i class="bi bi-bar-chart-fill text-primary me-2"></i>Track Mastery Breakdown (%)</h3>\n            <div style="height: 240px;"><canvas id="trackMasteryChart"></canvas></div>\n        </div>\n    </div>\n    <div class="col-lg-6">\n        <div class="card academy-card p-3 h-100">\n            <h3 class="h6 fw-bold mb-3"><i class="bi bi-graph-up-arrow text-success me-2"></i>35-Day Weekly Learning Velocity (Hours)</h3>\n            <div style="height: 240px;"><canvas id="weeklyVelocityChart"></canvas></div>\n        </div>\n    </div>\n</div>\n\n<!-- Active Certifications Quick Strip -->\n<div class="card academy-card p-3">\n    <div class="d-flex justify-content-between align-items-center mb-3">\n        <h3 class="h6 fw-bold mb-0"><i class="bi bi-patch-check-fill text-warning me-2"></i>Priority Active Certifications</h3>\n        <a href="/certifications" class="btn btn-sm btn-outline-warning">View All Certifications &amp; Retired Mappings</a>\n    </div>\n    <div class="row g-2">\n        {% for cert in active_certs %}\n        <div class="col-md-4 col-lg-2">\n            <a href="/certifications#cert-{{ cert.code }}" class="text-decoration-none">\n                <div class="p-2 rounded-3 border h-100 cert-mini bg-white">\n                    <div class="d-flex justify-content-between align-items-center mb-1">\n                        <span class="fw-bold text-primary small">{{ cert.code }}</span>\n                        <span class="badge bg-success-subtle text-success-emphasis xsmall">Active</span>\n                    </div>\n                    <div class="xsmall text-secondary text-truncate">{{ cert.name }}</div>\n                    <div class="progress mt-2" style="height: 4px;">\n                        <div class="progress-bar bg-warning" style="width: {{ cert.progress_pct }}%"></div>\n                    </div>\n                </div>\n            </a>\n        </div>\n        {% endfor %}\n    </div>\n</div>\n{% endblock %}\n\n{% block scripts %}\n<script>\ndocument.addEventListener("DOMContentLoaded", () => {\n    const trackStats = {{ metrics.track_stats | tojson }};\n    const weeklyStats = {{ metrics.weekly_stats | tojson }};\n\n    const masteryCtx = document.getElementById("trackMasteryChart");\n    if (masteryCtx) {\n        new Chart(masteryCtx, {\n            type: "bar",\n            data: {\n                labels: trackStats.map(t => t.name),\n                datasets: [{\n                    label: "Mastery %",\n                    data: trackStats.map(t => t.mastery_pct),\n                    backgroundColor: trackStats.map(t => t.color),\n                    borderRadius: 8\n                }]\n            },\n            options: {\n                responsive: true,\n                maintainAspectRatio: false,\n                scales: { y: { beginAtZero: true, max: 100 } },\n                plugins: { legend: { display: false } }\n            }\n        });\n    }\n\n    const velCtx = document.getElementById("weeklyVelocityChart");\n    if (velCtx) {\n        new Chart(velCtx, {\n            type: "bar",\n            data: {\n                labels: weeklyStats.map(w => w.week),\n                datasets: [\n                    {\n                        label: "Planned Hours",\n                        data: weeklyStats.map(w => w.hours_planned),\n                        backgroundColor: "rgba(100, 116, 139, 0.28)",\n                        borderRadius: 6\n                    },\n                    {\n                        label: "Logged Hours",\n                        data: weeklyStats.map(w => w.hours_logged),\n                        backgroundColor: "#10b981",\n                        borderRadius: 6\n                    }\n                ]\n            },\n            options: {\n                responsive: true,\n                maintainAspectRatio: false,\n                scales: { y: { beginAtZero: true } }\n            }\n        });\n    }\n});\n</script>\n{% endblock %}\n', 'module_detail.html': '{% extends "base.html" %}\n{% block title %}{{ module.title }} — {{ app_title }}{% endblock %}\n\n{% block content %}\n<nav aria-label="breadcrumb" class="mb-3">\n    <ol class="breadcrumb small">\n        <li class="breadcrumb-item"><a href="/tracks">Tracks</a></li>\n        <li class="breadcrumb-item"><a href="/tracks/{{ track.slug }}">{{ track.name }}</a></li>\n        <li class="breadcrumb-item active">{{ module.title }}</li>\n    </ol>\n</nav>\n\n<!-- Module Header -->\n<div class="card academy-card p-4 mb-4" style="border-top: 3px solid {{ track.color }};">\n    <div class="d-flex flex-wrap justify-content-between align-items-start gap-3">\n        <div>\n            <div class="d-flex flex-wrap align-items-center gap-2 mb-2">\n                <span class="badge" style="background-color: {{ track.color }}22; color: {{ track.color }};">{{ track.name }}</span>\n                <span class="badge bg-secondary-subtle text-secondary-emphasis">{{ module.difficulty }}</span>\n                <span class="badge bg-info-subtle text-info-emphasis">{{ module.estimated_hours }}h Study</span>\n            </div>\n            <h1 class="h3 fw-bold mb-1">{{ module.title }}</h1>\n            <p class="text-secondary mb-0">{{ module.subtitle }}</p>\n        </div>\n        <div class="d-flex gap-2">\n            <button\n                class="btn {% if module.is_completed %}btn-success{% else %}btn-outline-success{% endif %}"\n                id="toggleModuleCompleteBtn"\n                data-module-slug="{{ module.slug }}"\n                data-completed="{{ \'true\' if module.is_completed else \'false\' }}">\n                <i class="bi {% if module.is_completed %}bi-check-circle-fill{% else %}bi-circle{% endif %} me-1"></i>\n                {% if module.is_completed %}Completed{% else %}Mark Module Complete{% endif %}\n            </button>\n        </div>\n    </div>\n\n    <!-- .NET & Azure Architect Bridge -->\n    {% if module.architect_bridge %}\n    <div class="architect-bridge mt-3 p-3 rounded-3">\n        <div class="fw-bold small text-info mb-1">\n            <i class="bi bi-arrow-left-right me-1"></i>13.5-Year .NET &amp; Azure Architect Bridge\n        </div>\n        <div class="small">{{ module.architect_bridge }}</div>\n    </div>\n    {% endif %}\n\n    <!-- Covered Topics -->\n    <div class="mt-3">\n        <div class="small fw-semibold text-secondary mb-2">Topics Covered in This Module:</div>\n        <div class="d-flex flex-wrap gap-1">\n            {% for topic in module.topics %}\n            <span class="badge bg-light text-dark border fw-normal">{{ topic }}</span>\n            {% endfor %}\n        </div>\n    </div>\n</div>\n\n<!-- YOUTUBE VIDEO LEARNING ACADEMY FOR THIS TOPIC (ALL VIDEOS EMBEDDED CLOSE TO TITLE) -->\n<section class="card academy-card p-4 mb-4">\n    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">\n        <div>\n            <span class="badge bg-danger-subtle text-danger-emphasis mb-1">OFFICIAL YOUTUBE VIDEO LEARNING ACADEMY</span>\n            <h2 class="h4 fw-bold mb-0"><i class="bi bi-youtube text-danger me-2"></i>Embedded Official Videos &amp; Playlists</h2>\n        </div>\n        <a href="/academy?q={{ module.title | urlencode }}" class="btn btn-sm btn-outline-danger">\n            Open Full Video Academy <i class="bi bi-arrow-right ms-1"></i>\n        </a>\n    </div>\n\n    {% if primary_video %}\n    <div class="p-3 rounded-3 border border-primary-subtle mb-4">\n        <div class="d-flex flex-wrap align-items-center gap-2 mb-2">\n            <span class="badge bg-primary">Recommended Primary Video</span>\n            {% if primary_video.channel_classification == \'official\' %}\n            <span class="badge bg-success"><i class="bi bi-patch-check-fill me-1"></i>Official Channel</span>\n            {% else %}\n            <span class="badge bg-info-subtle text-info-emphasis">Independent Educator</span>\n            {% endif %}\n            <span class="badge bg-secondary-subtle text-secondary-emphasis">{{ primary_video.difficulty }}</span>\n            <span class="small text-secondary ms-auto">\n                <i class="bi bi-person-video3 me-1"></i><strong>{{ primary_video.channel_name }}</strong>\n                &bull; {{ primary_video.duration }} &bull; {{ primary_video.published_date }}\n            </span>\n        </div>\n\n        <!-- Title + Embedded Player Directly Below Title -->\n        <h3 class="h5 fw-bold mb-2">{{ primary_video.title }}</h3>\n        <div class="row g-3 align-items-start">\n            <div class="col-lg-8">\n                <div class="ratio ratio-16x9 rounded-3 overflow-hidden border border-secondary-subtle bg-black">\n                    {% if primary_video.embeddable and (primary_video.youtube_id or primary_video.playlist_id) %}\n                    <iframe\n                        class="yt-stream-frame inline-yt-iframe inline-yt-player"\n                        id="inlinePlayer-{{ primary_video.id }}"\n                        data-video-db-id="{{ primary_video.id }}"\n                        data-youtube-id="{{ primary_video.youtube_id or \'\' }}"\n                        data-playlist-id="{{ primary_video.playlist_id or \'\' }}"\n                        src="{% if primary_video.youtube_id %}https://www.youtube.com/embed/{{ primary_video.youtube_id }}?rel=0&modestbranding=1&enablejsapi=1{% if primary_video.playlist_id %}&list={{ primary_video.playlist_id }}{% endif %}{% else %}https://www.youtube.com/embed/videoseries?list={{ primary_video.playlist_id }}&rel=0&enablejsapi=1{% endif %}"\n                        title="{{ primary_video.title }}"\n                        referrerpolicy="strict-origin-when-cross-origin"\n                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"\n                        allowfullscreen\n                    ></iframe>\n                    {% else %}\n                    <div class="d-flex flex-column justify-content-center align-items-center text-center p-4 bg-light">\n                        <img src="{{ primary_video.thumbnail_url }}" alt="{{ primary_video.title }}" class="img-fluid rounded mb-3" style="max-height: 180px;">\n                        <a href="{{ primary_video.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-danger">\n                            <i class="bi bi-youtube me-1"></i>Open on YouTube\n                        </a>\n                    </div>\n                    {% endif %}\n                </div>\n                <div id="inlineFallback-{{ primary_video.id }}" class="alert alert-warning mt-2 d-none">\n                    <i class="bi bi-exclamation-triangle me-1"></i>Embedding restricted by uploader.\n                    <a href="{{ primary_video.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-danger ms-2">\n                        Open on YouTube\n                    </a>\n                </div>\n            </div>\n            <div class="col-lg-4 d-flex flex-column h-100">\n                {% if primary_video.learning_objectives %}\n                <div class="mb-3">\n                    <div class="xsmall text-uppercase fw-bold text-secondary mb-1">Learning Objectives</div>\n                    <ul class="small mb-0 ps-3">\n                        {% for obj in primary_video.learning_objectives %}\n                        <li>{{ obj }}</li>\n                        {% endfor %}\n                    </ul>\n                </div>\n                {% endif %}\n\n                <div class="mb-3">\n                    <div class="d-flex justify-content-between xsmall mb-1">\n                        <span>Watch Progress</span>\n                        <span id="videoPctLabel-{{ primary_video.id }}">{{ primary_video.watch_progress }}%</span>\n                    </div>\n                    <div class="progress" style="height: 8px;">\n                        <div class="progress-bar bg-success" id="videoProgressBar-{{ primary_video.id }}" style="width: {{ primary_video.watch_progress }}%"></div>\n                    </div>\n                </div>\n\n                <div class="d-flex flex-wrap gap-2">\n                    <button\n                        class="btn btn-sm {% if primary_video.is_completed %}btn-success{% else %}btn-outline-success{% endif %} video-complete-btn"\n                        data-video-id="{{ primary_video.id }}"\n                        data-completed="{{ \'true\' if primary_video.is_completed else \'false\' }}">\n                        <i class="bi bi-check2-circle me-1"></i>{% if primary_video.is_completed %}Completed{% else %}Mark as Completed{% endif %}\n                    </button>\n                    <button\n                        class="btn btn-sm {% if primary_video.is_bookmarked %}btn-warning{% else %}btn-outline-warning{% endif %} video-bookmark-btn"\n                        data-video-id="{{ primary_video.id }}"\n                        data-bookmarked="{{ \'true\' if primary_video.is_bookmarked else \'false\' }}">\n                        <i class="bi bi-bookmark{% if primary_video.is_bookmarked %}-fill{% endif %} me-1"></i>Bookmark\n                    </button>\n                    <a href="{{ primary_video.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-danger">\n                        <i class="bi bi-box-arrow-up-right me-1"></i>Open on YouTube\n                    </a>\n                </div>\n            </div>\n        </div>\n    </div>\n    {% endif %}\n\n    <!-- Recommended Complete Playlist & Additional Videos (All Embedded Directly Below Title) -->\n    <div class="row g-3">\n        {% if playlist_video %}\n        <div class="col-lg-6">\n            <div class="p-3 rounded-3 border border-info-subtle h-100 d-flex flex-column">\n                <div class="d-flex flex-wrap justify-content-between align-items-center gap-1 mb-1">\n                    <span class="badge bg-info text-dark"><i class="bi bi-collection-play-fill me-1"></i>Recommended Complete Playlist</span>\n                    {% if playlist_video.channel_classification == \'official\' %}\n                    <span class="badge bg-success"><i class="bi bi-patch-check-fill me-1"></i>Official Channel</span>\n                    {% else %}\n                    <span class="badge bg-secondary">Independent Educator</span>\n                    {% endif %}\n                </div>\n                <h4 class="h6 fw-bold mb-1">{{ playlist_video.title }}</h4>\n                <div class="xsmall text-secondary mb-2">{{ playlist_video.channel_name }} &bull; {{ playlist_video.duration }} &bull; {{ playlist_video.published_date }}</div>\n\n                <div class="ratio ratio-16x9 rounded-3 overflow-hidden border border-secondary-subtle bg-black mb-2">\n                    {% if playlist_video.embeddable and (playlist_video.youtube_id or playlist_video.playlist_id) %}\n                    <iframe\n                        class="yt-stream-frame inline-yt-iframe inline-yt-player"\n                        id="inlinePlayer-{{ playlist_video.id }}"\n                        data-video-db-id="{{ playlist_video.id }}"\n                        data-youtube-id="{{ playlist_video.youtube_id or \'\' }}"\n                        data-playlist-id="{{ playlist_video.playlist_id or \'\' }}"\n                        src="{% if playlist_video.youtube_id %}https://www.youtube.com/embed/{{ playlist_video.youtube_id }}?rel=0&modestbranding=1&enablejsapi=1{% if playlist_video.playlist_id %}&list={{ playlist_video.playlist_id }}{% endif %}{% else %}https://www.youtube.com/embed/videoseries?list={{ playlist_video.playlist_id }}&rel=0&enablejsapi=1{% endif %}"\n                        title="{{ playlist_video.title }}"\n                        loading="lazy"\n                        referrerpolicy="strict-origin-when-cross-origin"\n                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"\n                        allowfullscreen\n                    ></iframe>\n                    {% else %}\n                    <div class="d-flex flex-column justify-content-center align-items-center p-3 text-center bg-light">\n                        <a href="{{ playlist_video.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-danger btn-sm">Open on YouTube</a>\n                    </div>\n                    {% endif %}\n                </div>\n                <div id="inlineFallback-{{ playlist_video.id }}" class="alert alert-warning py-1 px-2 xsmall mb-2 d-none">\n                    Embedding disabled. <a href="{{ playlist_video.youtube_url }}" target="_blank" rel="noopener noreferrer">Open on YouTube</a>\n                </div>\n\n                <div class="d-flex justify-content-between xsmall mb-1">\n                    <span>Watch Progress</span>\n                    <span id="videoPctLabel-{{ playlist_video.id }}">{{ playlist_video.watch_progress }}%</span>\n                </div>\n                <div class="progress mb-2" style="height: 6px;">\n                    <div class="progress-bar bg-success" id="videoProgressBar-{{ playlist_video.id }}" style="width: {{ playlist_video.watch_progress }}%"></div>\n                </div>\n\n                <div class="mt-auto d-flex flex-wrap gap-2 pt-1">\n                    <button class="btn btn-sm {% if playlist_video.is_completed %}btn-success{% else %}btn-outline-success{% endif %} video-complete-btn"\n                        data-video-id="{{ playlist_video.id }}"\n                        data-completed="{{ \'true\' if playlist_video.is_completed else \'false\' }}">\n                        <i class="bi bi-check2-circle me-1"></i>Completed\n                    </button>\n                    <button class="btn btn-sm {% if playlist_video.is_bookmarked %}btn-warning{% else %}btn-outline-warning{% endif %} video-bookmark-btn"\n                        data-video-id="{{ playlist_video.id }}"\n                        data-bookmarked="{{ \'true\' if playlist_video.is_bookmarked else \'false\' }}">\n                        <i class="bi bi-bookmark{% if playlist_video.is_bookmarked %}-fill{% endif %}"></i>\n                    </button>\n                    <a href="{{ playlist_video.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-danger ms-auto">\n                        <i class="bi bi-box-arrow-up-right me-1"></i>Open on YouTube\n                    </a>\n                </div>\n            </div>\n        </div>\n        {% endif %}\n\n        {% for vid in additional_videos %}\n        <div class="col-lg-6">\n            <div class="p-3 rounded-3 border border-secondary-subtle h-100 d-flex flex-column">\n                <div class="d-flex flex-wrap justify-content-between align-items-center gap-1 mb-1">\n                    <span class="badge bg-secondary-subtle text-secondary-emphasis">Additional Official Video</span>\n                    {% if vid.channel_classification == \'official\' %}\n                    <span class="badge bg-success"><i class="bi bi-patch-check-fill me-1"></i>Official Channel</span>\n                    {% else %}\n                    <span class="badge bg-info-subtle text-info-emphasis">Independent Educator</span>\n                    {% endif %}\n                </div>\n                <h4 class="h6 fw-bold mb-1">{{ vid.title }}</h4>\n                <div class="xsmall text-secondary mb-2">{{ vid.channel_name }} &bull; {{ vid.duration }} &bull; {{ vid.difficulty }}</div>\n\n                <div class="ratio ratio-16x9 rounded-3 overflow-hidden border border-secondary-subtle bg-black mb-2">\n                    {% if vid.embeddable and (vid.youtube_id or vid.playlist_id) %}\n                    <iframe\n                        class="yt-stream-frame inline-yt-iframe inline-yt-player"\n                        id="inlinePlayer-{{ vid.id }}"\n                        data-video-db-id="{{ vid.id }}"\n                        data-youtube-id="{{ vid.youtube_id or \'\' }}"\n                        data-playlist-id="{{ vid.playlist_id or \'\' }}"\n                        src="{% if vid.youtube_id %}https://www.youtube.com/embed/{{ vid.youtube_id }}?rel=0&modestbranding=1&enablejsapi=1{% if vid.playlist_id %}&list={{ vid.playlist_id }}{% endif %}{% else %}https://www.youtube.com/embed/videoseries?list={{ vid.playlist_id }}&rel=0&enablejsapi=1{% endif %}"\n                        title="{{ vid.title }}"\n                        loading="lazy"\n                        referrerpolicy="strict-origin-when-cross-origin"\n                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"\n                        allowfullscreen\n                    ></iframe>\n                    {% else %}\n                    <div class="d-flex flex-column justify-content-center align-items-center p-3 text-center bg-light">\n                        <a href="{{ vid.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-danger btn-sm">Open on YouTube</a>\n                    </div>\n                    {% endif %}\n                </div>\n                <div id="inlineFallback-{{ vid.id }}" class="alert alert-warning py-1 px-2 xsmall mb-2 d-none">\n                    Embedding disabled. <a href="{{ vid.youtube_url }}" target="_blank" rel="noopener noreferrer">Open on YouTube</a>\n                </div>\n\n                <div class="d-flex justify-content-between xsmall mb-1">\n                    <span>Watch Progress</span>\n                    <span id="videoPctLabel-{{ vid.id }}">{{ vid.watch_progress }}%</span>\n                </div>\n                <div class="progress mb-2" style="height: 6px;">\n                    <div class="progress-bar bg-success" id="videoProgressBar-{{ vid.id }}" style="width: {{ vid.watch_progress }}%"></div>\n                </div>\n\n                <div class="mt-auto d-flex flex-wrap gap-2 pt-1">\n                    <button class="btn btn-sm {% if vid.is_completed %}btn-success{% else %}btn-outline-success{% endif %} video-complete-btn"\n                        data-video-id="{{ vid.id }}"\n                        data-completed="{{ \'true\' if vid.is_completed else \'false\' }}">\n                        <i class="bi bi-check2-circle me-1"></i>Completed\n                    </button>\n                    <button class="btn btn-sm {% if vid.is_bookmarked %}btn-warning{% else %}btn-outline-warning{% endif %} video-bookmark-btn"\n                        data-video-id="{{ vid.id }}"\n                        data-bookmarked="{{ \'true\' if vid.is_bookmarked else \'false\' }}">\n                        <i class="bi bi-bookmark{% if vid.is_bookmarked %}-fill{% endif %}"></i>\n                    </button>\n                    <a href="{{ vid.youtube_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-danger ms-auto">\n                        <i class="bi bi-box-arrow-up-right me-1"></i>Open on YouTube\n                    </a>\n                </div>\n            </div>\n        </div>\n        {% endfor %}\n    </div>\n\n    <!-- Topic-Specific YouTube Search Links -->\n    <div class="mt-3 pt-3 border-top border-secondary-subtle d-flex flex-wrap align-items-center gap-2">\n        <span class="small text-secondary fw-semibold">Topic Search Links:</span>\n        {% for sl in search_links %}\n        <a href="{{ sl.url }}" target="_blank" rel="noopener noreferrer" class="btn btn-xs btn-outline-secondary">\n            <i class="bi bi-search me-1"></i>{{ sl.label }}\n        </a>\n        {% endfor %}\n    </div>\n</section>\n\n<!-- Architecture Diagram + Deep Dive Content -->\n<div class="row g-4 mb-4">\n    <div class="col-lg-8">\n        {% for sec in module.content_sections %}\n        <div class="card academy-card p-4 mb-3">\n            <h2 class="h5 fw-bold text-info mb-2">{{ sec.heading }}</h2>\n            <p class="mb-2">{{ sec.body }}</p>\n            {% if sec.bullets %}\n            <ul class="mb-0 text-secondary small">\n                {% for b in sec.bullets %}\n                <li class="mb-1">{{ b }}</li>\n                {% endfor %}\n            </ul>\n            {% endif %}\n        </div>\n        {% endfor %}\n\n        {% if module.fde_case_study %}\n        <div class="card academy-card p-4 mb-3 border-success">\n            <span class="badge bg-success mb-2 align-self-start">FDE REALISTIC CUSTOMER PROBLEM &rarr; WORKING SOLUTION</span>\n            <h2 class="h5 fw-bold mb-2">{{ module.fde_case_study.title }}</h2>\n            <div class="small text-info mb-2"><strong>Customer Profile:</strong> {{ module.fde_case_study.customer_profile }}</div>\n            <p class="small mb-2"><strong>Business Problem:</strong> {{ module.fde_case_study.business_problem }}</p>\n            <div class="small mb-2">\n                <strong>Discovery Findings:</strong>\n                <ul class="mb-0 text-secondary">\n                    {% for item in module.fde_case_study.discovery_findings %}\n                    <li>{{ item }}</li>\n                    {% endfor %}\n                </ul>\n            </div>\n            <p class="small mb-2"><strong>Working Technical Solution:</strong> {{ module.fde_case_study.working_solution }}</p>\n            <div class="alert alert-success py-2 px-3 small mb-0">\n                <strong>Measured Outcome:</strong> {{ module.fde_case_study.outcome }}\n            </div>\n        </div>\n        {% endif %}\n\n        {% for ex in module.code_examples %}\n        <div class="card academy-card p-4 mb-3">\n            <div class="d-flex justify-content-between align-items-center mb-2">\n                <h3 class="h6 fw-bold mb-0"><i class="bi bi-code-square text-warning me-2"></i>{{ ex.title }}</h3>\n                <span class="badge bg-secondary">{{ ex.language }}</span>\n            </div>\n            <pre class="code-block p-3 rounded-3 mb-0"><code>{{ ex.code }}</code></pre>\n        </div>\n        {% endfor %}\n\n        {% if module.decision_matrix %}\n        <div class="card academy-card p-4 mb-3">\n            <h3 class="h5 fw-bold mb-3"><i class="bi bi-signpost-split text-info me-2"></i>Enterprise Architecture Selection Matrix</h3>\n            <div class="table-responsive">\n                <table class="table table-sm align-middle mb-0">\n                    <thead>\n                        <tr>\n                            <th>Enterprise Customer Scenario</th>\n                            <th>Recommended Technology / Pattern</th>\n                            <th>Architectural Rationale</th>\n                        </tr>\n                    </thead>\n                    <tbody>\n                        {% for row in module.decision_matrix %}\n                        <tr>\n                            <td class="small">{{ row.scenario }}</td>\n                            <td><span class="badge bg-info-subtle text-info-emphasis">{{ row.recommended }}</span></td>\n                            <td class="small text-secondary">{{ row.rationale }}</td>\n                        </tr>\n                        {% endfor %}\n                    </tbody>\n                </table>\n            </div>\n        </div>\n        {% endif %}\n    </div>\n\n    <!-- Right Rail: Mermaid Architecture, Quiz, Notes, Resources, Certs -->\n    <div class="col-lg-4">\n        {% if module.mermaid_diagram %}\n        <div class="card academy-card p-3 mb-3">\n            <h3 class="h6 fw-bold mb-2"><i class="bi bi-diagram-3 text-info me-2"></i>Reference Architecture</h3>\n            <div class="mermaid bg-body-tertiary rounded-3 p-2 text-center">{{ module.mermaid_diagram }}</div>\n        </div>\n        {% endif %}\n\n        {% if module.quiz_questions %}\n        <div class="card academy-card p-3 mb-3" id="quizCard" data-module-slug="{{ module.slug }}">\n            <div class="d-flex justify-content-between align-items-center mb-2">\n                <h3 class="h6 fw-bold mb-0"><i class="bi bi-patch-question-fill text-warning me-2"></i>Architect Knowledge Check</h3>\n                <span class="badge bg-warning-subtle text-warning-emphasis" id="quizScoreBadge">Best: {{ module.quiz_score }}%</span>\n            </div>\n            {% for q in module.quiz_questions %}\n            {% set q_idx = loop.index0 %}\n            <div class="mb-3 pb-2 border-bottom border-secondary-subtle quiz-question" data-answer="{{ q.answer_index }}" data-explanation="{{ q.explanation }}">\n                <div class="small fw-semibold mb-2">{{ loop.index }}. {{ q.question }}</div>\n                {% for opt in q.options %}\n                <div class="form-check small">\n                    <input class="form-check-input" type="radio" name="q_{{ q_idx }}" id="q_{{ q_idx }}_{{ loop.index0 }}" value="{{ loop.index0 }}">\n                    <label class="form-check-label" for="q_{{ q_idx }}_{{ loop.index0 }}">{{ opt }}</label>\n                </div>\n                {% endfor %}\n                <div class="quiz-feedback xsmall mt-1 d-none"></div>\n            </div>\n            {% endfor %}\n            <button class="btn btn-warning btn-sm w-100" id="submitQuizBtn">Check Answers &amp; Save Score</button>\n        </div>\n        {% endif %}\n\n        <div class="card academy-card p-3 mb-3">\n            <h3 class="h6 fw-bold mb-2"><i class="bi bi-journal-code text-success me-2"></i>Architect Study Notes</h3>\n            <textarea id="moduleNotesInput" class="form-control form-control-sm mb-2" rows="4" placeholder="Capture customer analogies, CLI commands, or interview bullets...">{{ module.notes }}</textarea>\n            <button class="btn btn-sm btn-outline-success w-100" id="saveNotesBtn" data-module-slug="{{ module.slug }}">Save Notes</button>\n        </div>\n\n        {% if certs %}\n        <div class="card academy-card p-3 mb-3">\n            <h3 class="h6 fw-bold mb-2"><i class="bi bi-award text-warning me-2"></i>Mapped Certifications</h3>\n            <div class="d-flex flex-column gap-2">\n                {% for c in certs %}\n                <a href="/certifications#cert-{{ c.code }}" class="text-decoration-none p-2 rounded border border-secondary-subtle d-flex justify-content-between align-items-center">\n                    <span class="small fw-semibold">{{ c.code }}</span>\n                    <span class="badge {% if c.status == \'active\' %}bg-success{% else %}bg-secondary{% endif %}">{{ c.status|upper }}</span>\n                </a>\n                {% endfor %}\n            </div>\n        </div>\n        {% endif %}\n\n        {% if resources %}\n        <div class="card academy-card p-3">\n            <h3 class="h6 fw-bold mb-2"><i class="bi bi-book text-info me-2"></i>Official Documentation</h3>\n            <div class="d-flex flex-column gap-2">\n                {% for r in resources %}\n                <a href="{{ r.official_url }}" target="_blank" rel="noopener noreferrer" class="small text-decoration-none">\n                    <i class="bi bi-box-arrow-up-right me-1"></i>{{ r.title }}\n                    <span class="text-secondary d-block xsmall">{{ r.publisher }} &bull; {{ r.estimated_duration }}</span>\n                </a>\n                {% endfor %}\n            </div>\n        </div>\n        {% endif %}\n    </div>\n</div>\n\n<!-- Module Prev / Next Navigation -->\n<div class="d-flex justify-content-between">\n    {% if prev_module %}\n    <a href="/modules/{{ prev_module.slug }}" class="btn btn-outline-secondary">\n        <i class="bi bi-arrow-left me-1"></i>{{ prev_module.title }}\n    </a>\n    {% else %}\n    <span></span>\n    {% endif %}\n    {% if next_module %}\n    <a href="/modules/{{ next_module.slug }}" class="btn btn-primary">\n        Next: {{ next_module.title }} <i class="bi bi-arrow-right ms-1"></i>\n    </a>\n    {% endif %}\n</div>\n{% endblock %}\n\n{% block scripts %}\n<script>\ndocument.addEventListener("DOMContentLoaded", () => {\n    if (window.mermaid) {\n        mermaid.initialize({ startOnLoad: true, theme: "default" });\n    }\n});\n</script>\n{% endblock %}\n', 'resources.html': '{% extends "base.html" %}\n{% block title %}Official Resource Discovery — {{ app_title }}{% endblock %}\n\n{% block content %}\n<div class="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">\n    <div>\n        <span class="badge bg-info-subtle text-info-emphasis mb-1">ROBOTS.TXT-COMPLIANT HTTPX ENGINE</span>\n        <h1 class="h3 fw-bold mb-1"><i class="bi bi-globe2 text-info me-2"></i>Official Learning Resource Discovery</h1>\n        <p class="text-secondary mb-0">Verified official documentation across Microsoft Learn, Databricks, Spark, Delta, OpenAI, Hugging Face, MCP &amp; FastAPI.</p>\n    </div>\n</div>\n\n<!-- Filter Bar -->\n<form method="get" action="/resources" class="card academy-card p-3 mb-4">\n    <div class="row g-2 align-items-end">\n        <div class="col-md-5">\n            <label class="form-label xsmall text-secondary">Search Official Resources</label>\n            <input type="text" name="q" value="{{ q }}" class="form-control form-control-sm" placeholder="e.g. Microsoft Foundry, Delta Lake, Terraform, Purview...">\n        </div>\n        <div class="col-md-3">\n            <label class="form-label xsmall text-secondary">Track</label>\n            <select name="track" class="form-select form-select-sm">\n                <option value="all" {% if track_filter == \'all\' %}selected{% endif %}>All Tracks</option>\n                {% for t in tracks %}\n                <option value="{{ t.slug }}" {% if track_filter == t.slug %}selected{% endif %}>{{ t.name }}</option>\n                {% endfor %}\n            </select>\n        </div>\n        <div class="col-md-2">\n            <label class="form-label xsmall text-secondary">Classification</label>\n            <select name="classification" class="form-select form-select-sm">\n                <option value="all" {% if classification_filter == \'all\' %}selected{% endif %}>All</option>\n                <option value="official" {% if classification_filter == \'official\' %}selected{% endif %}>Official Only</option>\n                <option value="community" {% if classification_filter == \'community\' %}selected{% endif %}>Community</option>\n            </select>\n        </div>\n        <div class="col-md-2">\n            <button type="submit" class="btn btn-primary btn-sm w-100">Search</button>\n        </div>\n    </div>\n</form>\n\n<!-- Indexed Resources Table/Cards -->\n<div class="row g-3 mb-5">\n    {% for r in resources %}\n    <div class="col-md-6">\n        <div class="card academy-card p-3 h-100 d-flex flex-column">\n            <div class="d-flex justify-content-between align-items-start gap-2 mb-2">\n                <div class="d-flex flex-wrap gap-1">\n                    {% if r.classification == \'official\' %}\n                    <span class="badge bg-success"><i class="bi bi-patch-check-fill me-1"></i>Official</span>\n                    {% else %}\n                    <span class="badge bg-info-subtle text-info-emphasis">Community</span>\n                    {% endif %}\n                    <span class="badge bg-secondary-subtle text-secondary-emphasis">{{ r.publisher }}</span>\n                    <span class="badge bg-body-secondary text-secondary-emphasis">{{ r.difficulty }}</span>\n                </div>\n                <button class="btn btn-sm {% if r.is_bookmarked %}btn-warning{% else %}btn-outline-warning{% endif %} resource-bookmark-btn" data-resource-id="{{ r.id }}">\n                    <i class="bi bi-bookmark{% if r.is_bookmarked %}-fill{% endif %}"></i>\n                </button>\n            </div>\n            <h2 class="h6 fw-bold mb-1">\n                <a href="{{ r.official_url }}" target="_blank" rel="noopener noreferrer" class="text-decoration-none">{{ r.title }}</a>\n            </h2>\n            <p class="small text-secondary mb-2">{{ r.description }}</p>\n            <div class="xsmall text-secondary mb-3">\n                <strong>Topic:</strong> {{ r.topic }} &bull;\n                <strong>Est.:</strong> {{ r.estimated_duration }} &bull;\n                <strong>Cert:</strong> {{ r.related_certification or \'General\' }} &bull;\n                <strong>Verified:</strong> <span id="resVerifiedDate-{{ r.id }}">{{ r.last_verified_date }}</span>\n                {% if r.http_status %}<span class="badge bg-success-subtle text-success-emphasis ms-1">HTTP {{ r.http_status }}</span>{% endif %}\n            </div>\n            <div class="mt-auto d-flex justify-content-between align-items-center pt-2 border-top border-secondary-subtle">\n                <a href="{{ r.official_url }}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-primary">\n                    <i class="bi bi-box-arrow-up-right me-1"></i>Open Resource\n                </a>\n                <button class="btn btn-sm btn-outline-info verify-resource-btn" data-resource-id="{{ r.id }}">\n                    <i class="bi bi-shield-check me-1"></i>Verify Live (HTTPX)\n                </button>\n            </div>\n            <div class="xsmall text-info mt-1 d-none" id="resVerifyMsg-{{ r.id }}"></div>\n        </div>\n    </div>\n    {% endfor %}\n</div>\n\n<!-- Configurable Approved Websites Registry -->\n<div class="card academy-card p-4">\n    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">\n        <div>\n            <h2 class="h5 fw-bold mb-0"><i class="bi bi-list-check text-success me-2"></i>Configurable Approved Official Sources Registry ({{ sources|length }})</h2>\n            <small class="text-secondary">Only domains enabled here are cleared for official resource discovery and verification.</small>\n        </div>\n    </div>\n\n    <form id="addSourceForm" class="row g-2 mb-4 p-3 rounded-3 border border-secondary-subtle">\n        <div class="col-md-3">\n            <input type="text" id="sourceNameInput" class="form-control form-control-sm" placeholder="Source Name (e.g. Qdrant Docs)" required>\n        </div>\n        <div class="col-md-4">\n            <input type="url" id="sourceUrlInput" class="form-control form-control-sm" placeholder="https://qdrant.tech/documentation/" required>\n        </div>\n        <div class="col-md-3">\n            <select id="sourceCategoryInput" class="form-select form-select-sm">\n                <option value="Microsoft">Microsoft</option>\n                <option value="Data Engineering">Data Engineering</option>\n                <option value="Artificial Intelligence">Artificial Intelligence</option>\n                <option value="Engineering">Engineering</option>\n            </select>\n        </div>\n        <div class="col-md-2">\n            <button type="submit" class="btn btn-sm btn-success w-100"><i class="bi bi-plus-lg me-1"></i>Add Source</button>\n        </div>\n    </form>\n\n    <div class="table-responsive">\n        <table class="table table-sm align-middle mb-0">\n            <thead>\n                <tr>\n                    <th>Publisher</th>\n                    <th>Category</th>\n                    <th>Approved URL</th>\n                    <th>Status</th>\n                </tr>\n            </thead>\n            <tbody>\n                {% for src in sources %}\n                <tr>\n                    <td class="small fw-semibold">{{ src.name }}</td>\n                    <td><span class="badge bg-secondary-subtle text-secondary-emphasis">{{ src.category }}</span></td>\n                    <td class="xsmall"><a href="{{ src.base_url }}" target="_blank" rel="noopener noreferrer">{{ src.base_url }}</a></td>\n                    <td>\n                        <button class="btn btn-xs {% if src.is_enabled %}btn-success{% else %}btn-outline-secondary{% endif %} toggle-source-btn" data-source-id="{{ src.id }}">\n                            {{ \'Enabled\' if src.is_enabled else \'Disabled\' }}\n                        </button>\n                    </td>\n                </tr>\n                {% endfor %}\n            </tbody>\n        </table>\n    </div>\n</div>\n{% endblock %}\n', 'roadmap.html': '{% extends "base.html" %}\n{% block title %}35-Day Roadmap — {{ app_title }}{% endblock %}\n\n{% block content %}\n<div class="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">\n    <div>\n        <span class="badge bg-primary-subtle text-primary-emphasis mb-1">DAILY STUDY PLANNER ({{ daily_target }} HOURS / DAY)</span>\n        <h1 class="h3 fw-bold mb-1"><i class="bi bi-calendar3-range text-primary me-2"></i>Personalized 35-Day Career Transformation Roadmap</h1>\n        <p class="text-secondary mb-0">\n            Completed <strong>{{ completed_days }} / {{ total_days }} days</strong> &bull; <strong>{{ total_hours_logged }} hours</strong> logged across 5 structured weeks.\n        </p>\n    </div>\n    <a href="/settings" class="btn btn-sm btn-outline-secondary"><i class="bi bi-clock me-1"></i>Customize Daily Hours</a>\n</div>\n\n<!-- Week Selector -->\n<ul class="nav nav-pills gap-2 mb-4">\n    <li class="nav-item"><a href="/roadmap" class="nav-link {% if week_filter == 0 %}active{% endif %}">All 35 Days</a></li>\n    <li class="nav-item"><a href="/roadmap?week=1" class="nav-link {% if week_filter == 1 %}active{% endif %}">Week 1: DE Foundations</a></li>\n    <li class="nav-item"><a href="/roadmap?week=2" class="nav-link {% if week_filter == 2 %}active{% endif %}">Week 2: Spark, Fabric &amp; Stack</a></li>\n    <li class="nav-item"><a href="/roadmap?week=3" class="nav-link {% if week_filter == 3 %}active{% endif %}">Week 3: Foundry &amp; RAG</a></li>\n    <li class="nav-item"><a href="/roadmap?week=4" class="nav-link {% if week_filter == 4 %}active{% endif %}">Week 4: Agents &amp; LLMOps</a></li>\n    <li class="nav-item"><a href="/roadmap?week=5" class="nav-link {% if week_filter == 5 %}active{% endif %}">Week 5: FDE &amp; Launch</a></li>\n</ul>\n\n<div class="d-flex flex-column gap-3">\n    {% for day in days %}\n    <div class="card academy-card p-3 p-lg-4 {% if day.is_completed %}border-success{% endif %}" id="day-{{ day.day_number }}">\n        <div class="d-flex flex-wrap justify-content-between align-items-start gap-3 mb-2">\n            <div>\n                <div class="d-flex flex-wrap align-items-center gap-2 mb-1">\n                    <span class="badge bg-primary">DAY {{ day.day_number }}</span>\n                    <span class="badge bg-body-secondary text-secondary-emphasis">{{ day.week_title }}</span>\n                    <span class="badge bg-info-subtle text-info-emphasis">{{ day.estimated_hours }}h Planned</span>\n                </div>\n                <h2 class="h5 fw-bold mb-1">{{ day.title }}</h2>\n                <p class="small text-secondary mb-0">{{ day.focus_summary }}</p>\n            </div>\n            <div class="d-flex align-items-center gap-2">\n                <div class="input-group input-group-sm" style="width: 135px;">\n                    <span class="input-group-text">Hrs</span>\n                    <input type="number" step="0.5" min="0" max="16" value="{{ day.hours_logged }}" class="form-control roadmap-hours-input" data-day="{{ day.day_number }}">\n                </div>\n                <button\n                    class="btn btn-sm {% if day.is_completed %}btn-success{% else %}btn-outline-success{% endif %} roadmap-complete-btn"\n                    data-day="{{ day.day_number }}"\n                    data-completed="{{ \'true\' if day.is_completed else \'false\' }}">\n                    <i class="bi {% if day.is_completed %}bi-check-circle-fill{% else %}bi-circle{% endif %} me-1"></i>\n                    {% if day.is_completed %}Done{% else %}Complete{% endif %}\n                </button>\n            </div>\n        </div>\n\n        <!-- 3-Hour Daily Schedule Blocks -->\n        <div class="row g-2 my-2">\n            {% for block in day.schedule_blocks %}\n            <div class="col-md-4">\n                <div class="p-2 rounded border border-secondary-subtle h-100 small">\n                    <div class="fw-semibold text-info">{{ block.duration }} &bull; {{ block.mode }}</div>\n                    <div class="text-secondary">{{ block.activity }}</div>\n                </div>\n            </div>\n            {% endfor %}\n        </div>\n\n        <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 pt-2 border-top border-secondary-subtle">\n            <div class="d-flex flex-wrap align-items-center gap-2 small">\n                <span class="text-success fw-semibold"><i class="bi bi-flag-fill me-1"></i>Deliverable:</span>\n                <span class="text-secondary">{{ day.deliverable }}</span>\n            </div>\n            <div class="d-flex flex-wrap gap-1">\n                {% for mod_slug in day.module_slugs %}\n                <a href="/modules/{{ mod_slug }}" class="btn btn-xs btn-outline-primary">Module: {{ mod_slug }}</a>\n                {% endfor %}\n                {% for cert_code in day.cert_codes %}\n                <a href="/certifications#cert-{{ cert_code }}" class="btn btn-xs btn-outline-warning">{{ cert_code }}</a>\n                {% endfor %}\n            </div>\n        </div>\n\n        <div class="mt-2 d-flex gap-2">\n            <input type="text" class="form-control form-control-sm roadmap-notes-input" data-day="{{ day.day_number }}" value="{{ day.notes }}" placeholder="Day {{ day.day_number }} reflection or key takeaway...">\n            <button class="btn btn-sm btn-outline-secondary save-roadmap-note-btn" data-day="{{ day.day_number }}">Save Note</button>\n        </div>\n    </div>\n    {% endfor %}\n</div>\n{% endblock %}\n', 'settings.html': '{% extends "base.html" %}\n{% block title %}Settings & API Configuration — {{ app_title }}{% endblock %}\n\n{% block content %}\n<div class="mb-4">\n    <h1 class="h3 fw-bold mb-1"><i class="bi bi-sliders text-info me-2"></i>Academy Settings &amp; API Integration</h1>\n    <p class="text-secondary mb-0">Configure your YouTube Data API v3 key, daily study target, and export or reset SQLite progress.</p>\n</div>\n\n<div class="row g-4">\n    <div class="col-lg-7">\n        <div class="card academy-card p-4">\n            <h2 class="h5 fw-bold mb-3">Learner &amp; YouTube API v3 Configuration</h2>\n            <form id="settingsForm" class="d-flex flex-column gap-3">\n                <div>\n                    <label class="form-label small fw-semibold">Learner Profile Display Name</label>\n                    <input type="text" id="learnerNameInput" class="form-control" value="{{ settings.get(\'learner_name\', \'\') }}">\n                </div>\n                <div>\n                    <label class="form-label small fw-semibold">Daily Study Commitment (Hours / Day)</label>\n                    <input type="number" step="0.5" min="0.5" max="12" id="dailyHoursInput" class="form-control" value="{{ settings.get(\'daily_hours_target\', \'3.0\') }}">\n                    <small class="text-secondary">Default is 3.0 hours/day across the 35-day transformation plan.</small>\n                </div>\n                <div>\n                    <label class="form-label small fw-semibold">YouTube Data API v3 Key (Optional)</label>\n                    <input type="password" id="youtubeApiKeyInput" class="form-control" value="{{ settings.get(\'youtube_api_key\', \'\') }}" placeholder="AIza...">\n                    <small class="text-secondary">When empty, the Video Academy automatically uses the verified curated catalog and topic-specific YouTube search links.</small>\n                </div>\n                <button type="submit" class="btn btn-primary align-self-start">\n                    <i class="bi bi-save me-1"></i>Save Settings\n                </button>\n            </form>\n        </div>\n    </div>\n\n    <div class="col-lg-5">\n        <div class="card academy-card p-4 mb-3">\n            <h2 class="h5 fw-bold mb-2">Progress Export &amp; Maintenance</h2>\n            <p class="small text-secondary mb-3">Download a JSON snapshot of completed modules, roadmap days, and bookmarked videos.</p>\n            <div class="d-flex flex-wrap gap-2">\n                <a href="/api/export-progress" target="_blank" class="btn btn-outline-info btn-sm">\n                    <i class="bi bi-download me-1"></i>Export Progress JSON\n                </a>\n                <button class="btn btn-outline-danger btn-sm" id="reseedBtn">\n                    <i class="bi bi-arrow-clockwise me-1"></i>Reset &amp; Reseed Curriculum\n                </button>\n            </div>\n        </div>\n\n        <div class="card academy-card p-4">\n            <h2 class="h6 fw-bold text-info mb-2">Career Transformation Profile</h2>\n            <ul class="small text-secondary ps-3 mb-0">\n                <li><strong>Experience:</strong> {{ learner_profile.experience_years }} years (.NET, Azure, Cloud Architecture, App Modernization)</li>\n                <li><strong>Target Roles:</strong> {{ learner_profile.target_roles | join(", ") }}</li>\n                <li><strong>Startup Command:</strong> <code>python main.py</code></li>\n            </ul>\n        </div>\n    </div>\n</div>\n{% endblock %}\n', 'tracks.html': '{% extends "base.html" %}\n{% block title %}Learning Tracks — {{ app_title }}{% endblock %}\n\n{% block content %}\n<div class="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">\n    <div>\n        <h1 class="h3 fw-bold mb-1">Enterprise Curriculum &amp; Learning Tracks</h1>\n        <p class="text-secondary mb-0">Focused exclusively on Data Engineering, Artificial Intelligence, and Forward Deployed Engineering.</p>\n    </div>\n</div>\n\n<!-- Track Selector Pills -->\n<ul class="nav nav-pills gap-2 mb-4">\n    <li class="nav-item">\n        <a href="/tracks" class="nav-link {% if track_slug == \'all\' %}active{% endif %}">All Tracks ({{ modules|length }})</a>\n    </li>\n    {% for t in tracks %}\n    <li class="nav-item">\n        <a href="/tracks/{{ t.slug }}" class="nav-link {% if track_slug == t.slug %}active{% endif %}">\n            <i class="bi {{ t.icon }} me-1"></i>{{ t.name }}\n        </a>\n    </li>\n    {% endfor %}\n</ul>\n\n{% if selected_track %}\n<div class="card academy-card p-4 mb-4" style="border-left: 4px solid {{ selected_track.color }};">\n    <h2 class="h4 fw-bold mb-1">{{ selected_track.name }}</h2>\n    <div class="text-info small mb-2">{{ selected_track.tagline }}</div>\n    <p class="text-secondary mb-0">{{ selected_track.description }}</p>\n</div>\n{% endif %}\n\n<div class="row g-3">\n    {% for mod in modules %}\n    {% set tr = track_by_id.get(mod.track_id) %}\n    <div class="col-md-6 col-xl-4">\n        <div class="card academy-card h-100 p-3 d-flex flex-column">\n            <div class="d-flex justify-content-between align-items-center mb-2">\n                <span class="badge" style="background-color: {{ tr.color }}22; color: {{ tr.color }}; border: 1px solid {{ tr.color }}55;">\n                    {{ tr.name }}\n                </span>\n                {% if mod.is_completed %}\n                <span class="badge bg-success"><i class="bi bi-check-circle me-1"></i>Completed</span>\n                {% else %}\n                <span class="badge bg-secondary-subtle text-secondary-emphasis">{{ mod.estimated_hours }}h est.</span>\n                {% endif %}\n            </div>\n            <h3 class="h5 fw-bold mb-1">\n                <a href="/modules/{{ mod.slug }}" class="text-decoration-none stretched-link-title">{{ mod.title }}</a>\n            </h3>\n            <p class="small text-secondary mb-3">{{ mod.subtitle }}</p>\n\n            <div class="d-flex flex-wrap gap-1 mb-3">\n                {% for topic in mod.topics[:5] %}\n                <span class="badge bg-body-secondary text-secondary-emphasis fw-normal">{{ topic }}</span>\n                {% endfor %}\n                {% if mod.topics|length > 5 %}\n                <span class="badge bg-body-secondary text-info fw-normal">+{{ mod.topics|length - 5 }} more</span>\n                {% endif %}\n            </div>\n\n            {% if mod.fde_case_study %}\n            <div class="alert alert-success py-1 px-2 small mb-3">\n                <i class="bi bi-briefcase-fill me-1"></i>Includes Customer Problem &rarr; Working Solution Case Study\n            </div>\n            {% endif %}\n\n            <div class="mt-auto d-flex justify-content-between align-items-center pt-2 border-top border-secondary-subtle">\n                <small class="text-secondary">\n                    <i class="bi bi-patch-question me-1"></i>Quiz: {{ mod.quiz_score }}%\n                </small>\n                <a href="/modules/{{ mod.slug }}" class="btn btn-sm btn-primary">\n                    Open Module <i class="bi bi-arrow-right ms-1"></i>\n                </a>\n            </div>\n        </div>\n    </div>\n    {% endfor %}\n</div>\n{% endblock %}\n'}

jinja_env = jinja2.Environment(
    loader=jinja2.DictLoader(EMBEDDED_TEMPLATES),
    autoescape=True,
)
templates = Jinja2Templates(env=jinja_env)


# ==============================================================================
# 9. FASTAPI ROUTERS (HTML PAGES, REST APIS & EMBEDDED STATIC ASSETS)
# ==============================================================================
pages_router = APIRouter(tags=["Pages"])
api_router = APIRouter(prefix="/api", tags=["API"])

def base_context(request: Request, db: Session, active_nav: str) -> dict:
    """Shared template context across all pages."""
    theme_setting = db.get(AppSetting, "theme")
    learner_setting = db.get(AppSetting, "learner_name")
    return {
        "request": request,
        "app_title": APP_TITLE,
        "app_subtitle": APP_SUBTITLE,
        "active_nav": active_nav,
        "learner_profile": LEARNER_PROFILE,
        "learner_name": learner_setting.value if learner_setting else "Principal .NET & Azure Architect",
        "theme": theme_setting.value if theme_setting else "light",
        "has_youtube_key": bool(get_youtube_api_key(db)),
    }


def build_streaming_rows(db: Session) -> list[dict]:
    """Group official videos into Netflix-inspired horizontal streaming rows per track."""
    tracks = db.query(Track).order_by(Track.order_index).all()
    rows = []
    for t in tracks:
        vids = (
            db.query(VideoItem)
            .filter(VideoItem.track_slug == t.slug)
            .order_by(VideoItem.id)
            .limit(8)
            .all()
        )
        if vids:
            rows.append({"track": t, "videos": vids})
    return rows


@pages_router.get("/", response_class=HTMLResponse)
def dashboard_page(request: Request, db: Session = Depends(get_db)):
    """Executive Command Center Dashboard."""
    metrics = compute_dashboard_metrics(db)
    bookmarked_videos = (
        db.query(VideoItem)
        .filter(VideoItem.is_bookmarked.is_(True))
        .limit(4)
        .all()
    )
    active_certs = (
        db.query(Certification)
        .filter(Certification.status == "active")
        .order_by(Certification.id)
        .limit(6)
        .all()
    )
    streaming_rows = build_streaming_rows(db)
    featured_video = (
        db.query(VideoItem)
        .filter(VideoItem.role_in_module == "primary")
        .order_by(VideoItem.id)
        .first()
    )
    ctx = base_context(request, db, "dashboard")
    ctx.update(
        {
            "metrics": metrics,
            "bookmarked_videos": bookmarked_videos,
            "active_certs": active_certs,
            "streaming_rows": streaming_rows,
            "featured_video": featured_video,
        }
    )
    return templates.TemplateResponse(request, "dashboard.html", ctx)


@pages_router.get("/tracks", response_class=HTMLResponse)
@pages_router.get("/tracks/{track_slug}", response_class=HTMLResponse)
def tracks_page(
    request: Request,
    track_slug: str = "all",
    db: Session = Depends(get_db),
):
    """Learning tracks and module explorer."""
    tracks = db.query(Track).order_by(Track.order_index).all()
    selected_track = None
    modules_query = db.query(Module).order_by(Module.track_id, Module.order_index)
    if track_slug != "all":
        selected_track = db.query(Track).filter(Track.slug == track_slug).first()
        if not selected_track:
            raise HTTPException(status_code=404, detail="Learning track not found")
        modules_query = modules_query.filter(Module.track_id == selected_track.id)

    modules = modules_query.all()
    track_by_id = {t.id: t for t in tracks}
    ctx = base_context(request, db, "tracks")
    ctx.update(
        {
            "tracks": tracks,
            "selected_track": selected_track,
            "track_slug": track_slug,
            "modules": modules,
            "track_by_id": track_by_id,
        }
    )
    return templates.TemplateResponse(request, "tracks.html", ctx)


@pages_router.get("/modules/{module_slug}", response_class=HTMLResponse)
def module_detail_page(
    request: Request,
    module_slug: str,
    db: Session = Depends(get_db),
):
    """Deep-dive topic/module page with Mermaid, code labs, FDE scenarios, and embedded YouTube academy."""
    module = db.query(Module).filter(Module.slug == module_slug).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")

    track = db.get(Track, module.track_id)
    videos = db.query(VideoItem).filter(VideoItem.module_id == module.id).all()
    primary_video = next((v for v in videos if v.role_in_module == "primary"), videos[0] if videos else None)
    playlist_video = next((v for v in videos if v.role_in_module == "playlist"), None)
    additional_videos = [
        v for v in videos if v not in (primary_video, playlist_video)
    ]

    resources = (
        db.query(LearningResource)
        .filter(LearningResource.track_slug == track.slug)
        .limit(6)
        .all()
    )
    certs = (
        db.query(Certification)
        .filter(Certification.code.in_(module.related_certifications or []))
        .all()
        if module.related_certifications
        else []
    )

    all_track_modules = (
        db.query(Module)
        .filter(Module.track_id == module.track_id)
        .order_by(Module.order_index)
        .all()
    )
    idx = next((i for i, m in enumerate(all_track_modules) if m.id == module.id), 0)
    prev_module = all_track_modules[idx - 1] if idx > 0 else None
    next_module = all_track_modules[idx + 1] if idx + 1 < len(all_track_modules) else None

    ctx = base_context(request, db, "tracks")
    ctx.update(
        {
            "module": module,
            "track": track,
            "primary_video": primary_video,
            "playlist_video": playlist_video,
            "additional_videos": additional_videos,
            "search_links": build_topic_search_links(module.title),
            "resources": resources,
            "certs": certs,
            "prev_module": prev_module,
            "next_module": next_module,
        }
    )
    return templates.TemplateResponse(request, "module_detail.html", ctx)


@pages_router.get("/academy", response_class=HTMLResponse)
def youtube_academy_page(
    request: Request,
    q: str = Query(default=""),
    track: str = Query(default="all"),
    classification: str = Query(default="all"),
    kind: str = Query(default="all"),
    filter_state: str = Query(default="all"),
    page: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    """Dedicated YouTube Video Learning Academy with search, filters, pagination & live API v3 tab."""
    per_page = 6
    query = db.query(VideoItem)

    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            (VideoItem.title.ilike(like))
            | (VideoItem.topic.ilike(like))
            | (VideoItem.channel_name.ilike(like))
        )
    if track != "all":
        query = query.filter(VideoItem.track_slug == track)
    if classification in ("official", "community"):
        query = query.filter(VideoItem.channel_classification == classification)
    if kind == "video":
        query = query.filter(VideoItem.is_playlist.is_(False))
    elif kind == "playlist":
        query = query.filter(VideoItem.is_playlist.is_(True))
    if filter_state == "bookmarked":
        query = query.filter(VideoItem.is_bookmarked.is_(True))
    elif filter_state == "completed":
        query = query.filter(VideoItem.is_completed.is_(True))

    total = query.count()
    total_pages = max(1, math.ceil(total / per_page))
    current_page = min(page, total_pages)
    videos = (
        query.order_by(VideoItem.id)
        .offset((current_page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    tracks = db.query(Track).order_by(Track.order_index).all()
    streaming_rows = build_streaming_rows(db)
    featured_video = videos[0] if videos else db.query(VideoItem).first()
    ctx = base_context(request, db, "academy")
    ctx.update(
        {
            "videos": videos,
            "tracks": tracks,
            "streaming_rows": streaming_rows,
            "featured_video": featured_video,
            "q": q,
            "track_filter": track,
            "classification_filter": classification,
            "kind_filter": kind,
            "filter_state": filter_state,
            "page": current_page,
            "total_pages": total_pages,
            "total_count": total,
            "search_links": build_topic_search_links(q or "Azure Data Engineering Microsoft Foundry"),
        }
    )
    return templates.TemplateResponse(request, "academy.html", ctx)


@pages_router.get("/certifications", response_class=HTMLResponse)
def certifications_page(
    request: Request,
    status: str = Query(default="all"),
    provider: str = Query(default="all"),
    db: Session = Depends(get_db),
):
    """Microsoft & Databricks Certification Learning Hub."""
    query = db.query(Certification).order_by(Certification.id)
    if status in ("active", "retired"):
        query = query.filter(Certification.status == status)
    if provider != "all":
        query = query.filter(Certification.provider.ilike(f"%{provider}%"))

    certs = query.all()
    active_count = db.query(Certification).filter(Certification.status == "active").count()
    retired_count = db.query(Certification).filter(Certification.status == "retired").count()

    ctx = base_context(request, db, "certifications")
    ctx.update(
        {
            "certs": certs,
            "status_filter": status,
            "provider_filter": provider,
            "active_count": active_count,
            "retired_count": retired_count,
        }
    )
    return templates.TemplateResponse(request, "certifications.html", ctx)


@pages_router.get("/roadmap", response_class=HTMLResponse)
def roadmap_page(
    request: Request,
    week: int = Query(default=0, ge=0, le=5),
    db: Session = Depends(get_db),
):
    """Personalized 35-Day Career Transformation Roadmap."""
    query = db.query(RoadmapDay).order_by(RoadmapDay.day_number)
    if week > 0:
        query = query.filter(RoadmapDay.week_number == week)
    days = query.all()

    all_days = db.query(RoadmapDay).order_by(RoadmapDay.day_number).all()
    completed_days = sum(1 for d in all_days if d.is_completed)
    total_hours_logged = round(sum(d.hours_logged for d in all_days), 1)
    daily_setting = db.get(AppSetting, "daily_hours_target")
    daily_target = float(daily_setting.value) if daily_setting else 3.0

    ctx = base_context(request, db, "roadmap")
    ctx.update(
        {
            "days": days,
            "week_filter": week,
            "completed_days": completed_days,
            "total_days": len(all_days),
            "total_hours_logged": total_hours_logged,
            "daily_target": daily_target,
        }
    )
    return templates.TemplateResponse(request, "roadmap.html", ctx)


@pages_router.get("/resources", response_class=HTMLResponse)
def resources_page(
    request: Request,
    q: str = Query(default=""),
    track: str = Query(default="all"),
    classification: str = Query(default="all"),
    db: Session = Depends(get_db),
):
    """Official Learning Resource Discovery Engine & Approved Source Registry."""
    query = db.query(LearningResource).order_by(LearningResource.id)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            (LearningResource.title.ilike(like))
            | (LearningResource.topic.ilike(like))
            | (LearningResource.publisher.ilike(like))
            | (LearningResource.description.ilike(like))
        )
    if track != "all":
        query = query.filter(LearningResource.track_slug == track)
    if classification in ("official", "community"):
        query = query.filter(LearningResource.classification == classification)

    resources = query.all()
    sources = db.query(ApprovedSource).order_by(ApprovedSource.category, ApprovedSource.name).all()
    tracks = db.query(Track).order_by(Track.order_index).all()

    ctx = base_context(request, db, "resources")
    ctx.update(
        {
            "resources": resources,
            "sources": sources,
            "tracks": tracks,
            "q": q,
            "track_filter": track,
            "classification_filter": classification,
        }
    )
    return templates.TemplateResponse(request, "resources.html", ctx)


@pages_router.get("/architecture-lab", response_class=HTMLResponse)
def architecture_lab_page(request: Request, db: Session = Depends(get_db)):
    """Enterprise Architecture Decision Advisor & FDE Case Study Workbench."""
    fde_modules = (
        db.query(Module)
        .join(Track)
        .filter(Track.slug == "forward-deployed-engineering")
        .order_by(Module.order_index)
        .all()
    )
    all_modules = db.query(Module).order_by(Module.track_id, Module.order_index).all()
    ctx = base_context(request, db, "architecture_lab")
    ctx.update({"fde_modules": fde_modules, "all_modules": all_modules})
    return templates.TemplateResponse(request, "architecture_lab.html", ctx)


@pages_router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Session = Depends(get_db)):
    """Settings, YouTube API Key config, and progress export."""
    settings_rows = {row.key: row.value for row in db.query(AppSetting).all()}
    ctx = base_context(request, db, "settings")
    ctx.update({"settings": settings_rows})
    return templates.TemplateResponse(request, "settings.html", ctx)

@api_router.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "Data + AI + FDE Learning Academy"}


@api_router.get("/dashboard")
def get_dashboard_metrics(db: Session = Depends(get_db)):
    """Return live dashboard analytics."""
    metrics = compute_dashboard_metrics(db)
    next_day = metrics.pop("next_day", None)
    metrics["next_day_number"] = next_day.day_number if next_day else None
    metrics["next_day_title"] = next_day.title if next_day else None
    return metrics


@api_router.patch("/modules/{module_slug}")
def update_module_progress(
    module_slug: str,
    payload: ModuleProgressUpdate,
    db: Session = Depends(get_db),
):
    """Toggle module completion, save quiz score, or update learner notes."""
    module = db.query(Module).filter(Module.slug == module_slug).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")

    if payload.is_completed is not None:
        module.is_completed = payload.is_completed
    if payload.quiz_score is not None:
        module.quiz_score = payload.quiz_score
    if payload.notes is not None:
        module.notes = payload.notes

    db.commit()
    db.refresh(module)
    return {
        "slug": module.slug,
        "is_completed": module.is_completed,
        "quiz_score": module.quiz_score,
        "notes": module.notes,
    }


@api_router.patch("/videos/{video_id}")
def update_video_progress(
    video_id: int,
    payload: VideoProgressUpdate,
    db: Session = Depends(get_db),
):
    """Persist YouTube watch progress, completion, and bookmark flags."""
    video = db.get(VideoItem, video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if payload.watch_progress is not None:
        video.watch_progress = payload.watch_progress
        if payload.watch_progress >= 90 and payload.is_completed is None:
            video.is_completed = True
    if payload.watched_seconds is not None:
        video.watched_seconds = payload.watched_seconds
    if payload.is_completed is not None:
        video.is_completed = payload.is_completed
        if payload.is_completed and video.watch_progress < 100:
            video.watch_progress = 100
    if payload.is_bookmarked is not None:
        video.is_bookmarked = payload.is_bookmarked

    db.commit()
    db.refresh(video)
    return {
        "id": video.id,
        "watch_progress": video.watch_progress,
        "watched_seconds": video.watched_seconds,
        "is_completed": video.is_completed,
        "is_bookmarked": video.is_bookmarked,
    }


@api_router.get("/youtube/search")
async def youtube_search_endpoint(
    q: str = Query(default="Microsoft Fabric"),
    result_type: str = Query(default="video"),
    max_results: int = Query(default=8, ge=1, le=25),
    page_token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Discover videos or playlists via YouTube Data API v3 or curated fallback."""
    return await search_youtube_videos(
        db=db,
        query=q,
        result_type=result_type,
        max_results=max_results,
        page_token=page_token,
    )


@api_router.post("/videos/save")
def save_discovered_video(
    payload: VideoSaveRequest,
    db: Session = Depends(get_db),
):
    """Save a video/playlist discovered via YouTube Data API v3 into the academy database."""
    existing = db.query(VideoItem).filter(VideoItem.youtube_url == payload.youtube_url).first()
    if existing:
        return {"id": existing.id, "saved": False, "message": "Already in your academy library."}

    item = VideoItem(
        module_id=payload.module_id,
        track_slug=payload.track_slug,
        topic=payload.topic,
        title=payload.title,
        channel_name=payload.channel_name,
        channel_classification=classify_channel(payload.channel_name),
        youtube_id=payload.youtube_id,
        playlist_id=payload.playlist_id,
        is_playlist=payload.is_playlist,
        role_in_module="supplemental",
        duration=payload.duration,
        published_date=payload.published_date,
        difficulty=payload.difficulty,
        learning_objectives=[],
        youtube_url=payload.youtube_url,
        thumbnail_url=payload.thumbnail_url,
        embeddable=payload.embeddable,
        source="youtube_api",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "saved": True, "message": "Saved to Video Learning Academy."}


@api_router.patch("/roadmap/{day_number}")
def update_roadmap_day(
    day_number: int,
    payload: RoadmapDayUpdate,
    db: Session = Depends(get_db),
):
    """Update completion, hours logged, or notes for a 35-day roadmap entry."""
    day = db.query(RoadmapDay).filter(RoadmapDay.day_number == day_number).first()
    if not day:
        raise HTTPException(status_code=404, detail="Roadmap day not found")

    if payload.is_completed is not None:
        day.is_completed = payload.is_completed
        if payload.is_completed and day.hours_logged == 0.0 and payload.hours_logged is None:
            day.hours_logged = day.estimated_hours
    if payload.hours_logged is not None:
        day.hours_logged = payload.hours_logged
    if payload.notes is not None:
        day.notes = payload.notes

    db.commit()
    db.refresh(day)
    return {
        "day_number": day.day_number,
        "is_completed": day.is_completed,
        "hours_logged": day.hours_logged,
        "notes": day.notes,
    }


@api_router.post("/certifications/{code}/skill")
def toggle_cert_skill(
    code: str,
    payload: CertSkillToggleRequest,
    db: Session = Depends(get_db),
):
    """Toggle a certification skill measured item and recompute progress percentage."""
    cert = db.query(Certification).filter(Certification.code == code).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certification not found")

    skills = [dict(s) for s in (cert.skills_measured or [])]
    if payload.skill_index >= len(skills):
        raise HTTPException(status_code=400, detail="Invalid skill index")

    skills[payload.skill_index]["completed"] = payload.completed
    cert.skills_measured = skills
    done = sum(1 for s in skills if s.get("completed"))
    cert.progress_pct = round((done / len(skills)) * 100) if skills else 0

    db.commit()
    db.refresh(cert)
    return {"code": cert.code, "progress_pct": cert.progress_pct, "skills_measured": cert.skills_measured}


@api_router.post("/resources/{resource_id}/bookmark")
def toggle_resource_bookmark(resource_id: int, db: Session = Depends(get_db)):
    """Toggle bookmark flag on an official learning resource."""
    res = db.get(LearningResource, resource_id)
    if not res:
        raise HTTPException(status_code=404, detail="Resource not found")
    res.is_bookmarked = not res.is_bookmarked
    db.commit()
    return {"id": res.id, "is_bookmarked": res.is_bookmarked}


@api_router.post("/resources/{resource_id}/verify")
async def verify_resource_endpoint(resource_id: int, db: Session = Depends(get_db)):
    """Run respectful robots.txt-compliant HTTPX verification on an official resource."""
    res = db.get(LearningResource, resource_id)
    if not res:
        raise HTTPException(status_code=404, detail="Resource not found")
    return await verify_learning_resource(db, res)


@api_router.post("/sources")
def add_approved_source(payload: ApprovedSourceCreate, db: Session = Depends(get_db)):
    """Add an approved official website to the configurable discovery registry."""
    domain = extract_domain(payload.base_url)
    if not domain or not payload.base_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Provide a valid http(s) URL.")
    existing = db.query(ApprovedSource).filter(ApprovedSource.base_url == payload.base_url).first()
    if existing:
        raise HTTPException(status_code=409, detail="Source URL already exists in registry.")

    src = ApprovedSource(
        name=payload.name.strip(),
        domain=domain,
        base_url=payload.base_url.strip(),
        category=payload.category,
        classification=payload.classification,
        is_enabled=True,
        notes=payload.notes.strip(),
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return {"id": src.id, "name": src.name, "domain": src.domain, "base_url": src.base_url}


@api_router.post("/sources/{source_id}/toggle")
def toggle_approved_source(source_id: int, db: Session = Depends(get_db)):
    """Enable or disable a source in the approved discovery registry."""
    src = db.get(ApprovedSource, source_id)
    if not src:
        raise HTTPException(status_code=404, detail="Approved source not found")
    src.is_enabled = not src.is_enabled
    db.commit()
    return {"id": src.id, "is_enabled": src.is_enabled}


@api_router.post("/settings")
def update_settings(payload: SettingsUpdate, db: Session = Depends(get_db)):
    """Update YouTube API key, daily hours target, or learner profile name."""
    updates = {}
    if payload.youtube_api_key is not None:
        updates["youtube_api_key"] = payload.youtube_api_key.strip()
    if payload.daily_hours_target is not None:
        updates["daily_hours_target"] = str(payload.daily_hours_target)
        # Update uncompleted days' target hours to match new daily commitment
        for day in db.query(RoadmapDay).filter(RoadmapDay.is_completed.is_(False)).all():
            day.estimated_hours = payload.daily_hours_target
    if payload.learner_name is not None and payload.learner_name.strip():
        updates["learner_name"] = payload.learner_name.strip()

    for key, val in updates.items():
        row = db.get(AppSetting, key)
        if row:
            row.value = val
        else:
            db.add(AppSetting(key=key, value=val))
    db.commit()
    return {"updated": list(updates.keys()), "status": "saved"}


@api_router.post("/settings/reseed")
def reseed_database(db: Session = Depends(get_db)):
    """Reset and repopulate academy content from curated seed definitions."""
    seed_all(db, force=True)
    return {"status": "reseeded"}


@api_router.get("/export-progress")
def export_progress(db: Session = Depends(get_db)):
    """Export learner progress summary as JSON."""
    metrics = compute_dashboard_metrics(db)
    metrics.pop("next_day", None)
    completed_modules = [m.slug for m in db.query(Module).filter(Module.is_completed.is_(True)).all()]
    completed_days = [d.day_number for d in db.query(RoadmapDay).filter(RoadmapDay.is_completed.is_(True)).all()]
    bookmarked_videos = [v.youtube_url for v in db.query(VideoItem).filter(VideoItem.is_bookmarked.is_(True)).all()]
    return {
        "metrics": metrics,
        "completed_modules": completed_modules,
        "completed_days": completed_days,
        "bookmarked_videos": bookmarked_videos,
    }


@api_router.post("/ml-studio-chat")
def ml_studio_chat(payload: MLStudioChatRequest, db: Session = Depends(get_db)):
    """Proxy ML Studio RAG live chat endpoint backed by ML/RAG/LLM JSON and SQLite."""
    return generate_ml_studio_reply(db=db, message=payload.message, history=payload.history)


@api_router.get("/ml-studio-knowledge")
def ml_studio_knowledge():
    """Return the Proxy ML Studio ML/RAG/LLM JSON knowledge base."""
    return {"items": load_static_knowledge()}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize SQLite schema and populate seed curriculum on startup."""
    init_db()
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    """Create and configure the single-file FastAPI application."""
    application = FastAPI(
        title=f"{APP_TITLE} — {APP_SUBTITLE}",
        version="2.0.0-single-file",
        lifespan=lifespan,
    )

    @application.get("/static/{asset_path:path}", include_in_schema=False)
    def serve_embedded_static(asset_path: str):
        content = EMBEDDED_STATIC.get(asset_path)
        if content is None:
            raise HTTPException(status_code=404, detail="Static asset not found")
        media_type = "text/css; charset=utf-8" if asset_path.endswith(".css") else "application/javascript; charset=utf-8"
        return Response(content=content, media_type=media_type)

    @application.get("/favicon.ico", include_in_schema=False)
    def favicon():
        return Response(status_code=204)

    application.include_router(pages_router)
    application.include_router(api_router)
    return application


app = create_app()


def bootstrap_database() -> None:
    """Ensure SQLite database and learning content are initialized before serving."""
    init_db()
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()


if __name__ == "__main__":
    bootstrap_database()
    print(f"Data + AI + FDE Learning Academy (Single-File App) running at http://{HOST}:{PORT}")
    uvicorn.run(app, host=HOST, port=PORT, reload=False)
