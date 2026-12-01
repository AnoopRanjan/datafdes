"""Pydantic request and response schemas for REST API endpoints."""

from typing import Optional
from pydantic import BaseModel, Field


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

