"""Proxy ML Studio RAG Chat Engine powered by JSON ML/RAG/LLM knowledge + live SQLite index."""

import json
import math
from pathlib import Path
import re
from typing import Optional
import numpy as np
from sqlalchemy.orm import Session

from app.models import Certification, LearningResource, Module, RoadmapDay, VideoItem

KNOWLEDGE_FILE = Path(__file__).resolve().parent.parent / "data" / "ml_studio_knowledge.json"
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
    """Load curated ML, Google AI/RAG, LLM, and Academy knowledge JSON records."""
    if not KNOWLEDGE_FILE.exists():
        return []
    with KNOWLEDGE_FILE.open("r", encoding="utf-8") as fh:
        return json.load(fh)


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
