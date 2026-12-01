"""Analytics and progress aggregation service for the Executive Dashboard."""

from sqlalchemy.orm import Session

from app.models import (
    AppSetting,
    Certification,
    LearningResource,
    Module,
    RoadmapDay,
    Track,
    VideoItem,
)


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
