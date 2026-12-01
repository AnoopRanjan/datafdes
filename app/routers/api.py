"""REST API endpoints for progress tracking, YouTube API v3 search, and resource verification."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    AppSetting,
    ApprovedSource,
    Certification,
    LearningResource,
    Module,
    RoadmapDay,
    VideoItem,
)
from app.schemas import (
    ApprovedSourceCreate,
    CertSkillToggleRequest,
    MLStudioChatRequest,
    ModuleProgressUpdate,
    RoadmapDayUpdate,
    SettingsUpdate,
    VideoProgressUpdate,
    VideoSaveRequest,
)
from app.seed import seed_all
from app.services.analytics_service import compute_dashboard_metrics
from app.services.discovery_service import extract_domain, verify_learning_resource
from app.services.ml_studio_bot import generate_ml_studio_reply, load_static_knowledge
from app.services.youtube_service import classify_channel, search_youtube_videos

router = APIRouter(prefix="/api", tags=["API"])


@router.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "Data + AI + FDE Learning Academy"}


@router.get("/dashboard")
def get_dashboard_metrics(db: Session = Depends(get_db)):
    """Return live dashboard analytics."""
    metrics = compute_dashboard_metrics(db)
    next_day = metrics.pop("next_day", None)
    metrics["next_day_number"] = next_day.day_number if next_day else None
    metrics["next_day_title"] = next_day.title if next_day else None
    return metrics


@router.patch("/modules/{module_slug}")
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


@router.patch("/videos/{video_id}")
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


@router.get("/youtube/search")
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


@router.post("/videos/save")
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


@router.patch("/roadmap/{day_number}")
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


@router.post("/certifications/{code}/skill")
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


@router.post("/resources/{resource_id}/bookmark")
def toggle_resource_bookmark(resource_id: int, db: Session = Depends(get_db)):
    """Toggle bookmark flag on an official learning resource."""
    res = db.get(LearningResource, resource_id)
    if not res:
        raise HTTPException(status_code=404, detail="Resource not found")
    res.is_bookmarked = not res.is_bookmarked
    db.commit()
    return {"id": res.id, "is_bookmarked": res.is_bookmarked}


@router.post("/resources/{resource_id}/verify")
async def verify_resource_endpoint(resource_id: int, db: Session = Depends(get_db)):
    """Run respectful robots.txt-compliant HTTPX verification on an official resource."""
    res = db.get(LearningResource, resource_id)
    if not res:
        raise HTTPException(status_code=404, detail="Resource not found")
    return await verify_learning_resource(db, res)


@router.post("/sources")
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


@router.post("/sources/{source_id}/toggle")
def toggle_approved_source(source_id: int, db: Session = Depends(get_db)):
    """Enable or disable a source in the approved discovery registry."""
    src = db.get(ApprovedSource, source_id)
    if not src:
        raise HTTPException(status_code=404, detail="Approved source not found")
    src.is_enabled = not src.is_enabled
    db.commit()
    return {"id": src.id, "is_enabled": src.is_enabled}


@router.post("/settings")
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


@router.post("/settings/reseed")
def reseed_database(db: Session = Depends(get_db)):
    """Reset and repopulate academy content from curated seed definitions."""
    seed_all(db, force=True)
    return {"status": "reseeded"}


@router.get("/export-progress")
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


@router.post("/ml-studio-chat")
def ml_studio_chat(payload: MLStudioChatRequest, db: Session = Depends(get_db)):
    """Proxy ML Studio RAG live chat endpoint backed by ML/RAG/LLM JSON and SQLite."""
    return generate_ml_studio_reply(db=db, message=payload.message, history=payload.history)


@router.get("/ml-studio-knowledge")
def ml_studio_knowledge():
    """Return the Proxy ML Studio ML/RAG/LLM JSON knowledge base."""
    return {"items": load_static_knowledge()}

