"""SQLAlchemy ORM models for the Data + AI + FDE Learning Academy."""

from datetime import datetime, timezone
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
)
from sqlalchemy.orm import relationship

from app.database import Base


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
