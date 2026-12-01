"""Idempotent database seeding for the Data + AI + FDE Learning Academy."""

import os
from sqlalchemy.orm import Session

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
from app.seed.ai_track import AI_MODULES, AI_TRACK
from app.seed.certifications_seed import CERTIFICATIONS_SEED
from app.seed.data_engineering import DATA_ENGINEERING_MODULES, DATA_ENGINEERING_TRACK
from app.seed.fde_track import FDE_MODULES, FDE_TRACK
from app.seed.resources_seed import APPROVED_SOURCES_SEED, LEARNING_RESOURCES_SEED
from app.seed.roadmap_seed import ROADMAP_DAYS_SEED
from app.seed.videos_seed import VIDEOS_SEED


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
