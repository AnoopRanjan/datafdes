"""Jinja2 HTML page routes for the Data + AI + FDE Learning Academy."""

import math
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import APP_SUBTITLE, APP_TITLE, LEARNER_PROFILE
from app.database import get_db
from app.models import (
    AppSetting,
    ApprovedSource,
    Certification,
    LearningResource,
    Module,
    RoadmapDay,
    Track,
    VideoItem,
)
from app.services.analytics_service import compute_dashboard_metrics
from app.services.youtube_service import build_topic_search_links, get_youtube_api_key

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(tags=["Pages"])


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


@router.get("/", response_class=HTMLResponse)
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


@router.get("/tracks", response_class=HTMLResponse)
@router.get("/tracks/{track_slug}", response_class=HTMLResponse)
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


@router.get("/modules/{module_slug}", response_class=HTMLResponse)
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


@router.get("/academy", response_class=HTMLResponse)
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


@router.get("/certifications", response_class=HTMLResponse)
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


@router.get("/roadmap", response_class=HTMLResponse)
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


@router.get("/resources", response_class=HTMLResponse)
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


@router.get("/architecture-lab", response_class=HTMLResponse)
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


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Session = Depends(get_db)):
    """Settings, YouTube API Key config, and progress export."""
    settings_rows = {row.key: row.value for row in db.query(AppSetting).all()}
    ctx = base_context(request, db, "settings")
    ctx.update({"settings": settings_rows})
    return templates.TemplateResponse(request, "settings.html", ctx)
