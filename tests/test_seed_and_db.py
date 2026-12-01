"""Tests for database initialization, idempotent seeding, and curriculum completeness."""

from main import (
    ApprovedSource,
    Certification,
    LearningResource,
    Module,
    RoadmapDay,
    Track,
    VideoItem,
    seed_all,
)


def test_idempotent_seeding(db_session):
    """Running seed_all twice without force must not duplicate records."""
    initial_tracks = db_session.query(Track).count()
    initial_modules = db_session.query(Module).count()
    seed_all(db_session, force=False)
    assert db_session.query(Track).count() == initial_tracks == 3
    assert db_session.query(Module).count() == initial_modules == 15


def test_every_module_has_primary_video_and_playlist(db_session):
    """Every topic module must have official embeddable primary video, playlist, and supplemental videos."""
    modules = db_session.query(Module).all()
    assert len(modules) == 15
    for mod in modules:
        videos = db_session.query(VideoItem).filter(VideoItem.module_id == mod.id).all()
        roles = {v.role_in_module for v in videos}
        assert "primary" in roles, f"Missing primary video for {mod.slug}"
        assert "playlist" in roles, f"Missing playlist for {mod.slug}"
        for vid in videos:
            assert vid.channel_classification == "official", f"Expected official upload for {vid.title}"
            assert vid.embeddable is True
            assert vid.youtube_id or vid.playlist_id


def test_every_fde_module_has_customer_problem_and_solution(db_session):
    """Every Forward Deployed Engineering module must include a realistic customer problem & working solution."""
    fde_track = db_session.query(Track).filter(Track.slug == "forward-deployed-engineering").first()
    assert fde_track is not None
    fde_modules = db_session.query(Module).filter(Module.track_id == fde_track.id).all()
    assert len(fde_modules) == 4
    for mod in fde_modules:
        case = mod.fde_case_study
        assert isinstance(case, dict) and case.get("business_problem"), f"Missing customer problem on {mod.slug}"
        assert case.get("working_solution"), f"Missing working solution on {mod.slug}"
        assert case.get("outcome"), f"Missing outcome on {mod.slug}"


def test_35_day_roadmap_completeness(db_session):
    """Roadmap must contain Days 1..35 averaging 3 hours/day default."""
    days = db_session.query(RoadmapDay).order_by(RoadmapDay.day_number).all()
    assert len(days) == 35
    assert [d.day_number for d in days] == list(range(1, 36))
    assert all(d.estimated_hours == 3.0 for d in days)
    assert all(len(d.schedule_blocks) == 3 for d in days)


def test_certification_active_and_retired_mappings(db_session):
    """Retired certifications must be explicitly labeled with active replacements."""
    certs = {c.code: c for c in db_session.query(Certification).all()}
    assert certs["DP-203"].status == "retired"
    assert certs["DP-203"].replacement_code == "DP-700"
    assert certs["DP-700"].status == "active"

    assert certs["AI-900"].status == "retired"
    assert certs["AI-900"].replacement_code == "AI-901"
    assert certs["AI-901"].status == "active"

    assert certs["AI-102"].status == "retired"
    assert certs["AI-102"].replacement_code == "AI-103"
    assert certs["AI-103"].status == "active"

    assert certs["AZ-204"].status == "retired"
    assert certs["AZ-204"].replacement_code == "AI-200"
    assert certs["AZ-305"].status == "active"
    assert certs["GH-300"].status == "active"
    assert certs["DBX-DE-ASSOC"].status == "active"


def test_official_sources_and_resources_populated(db_session):
    """Approved official registry and curated resources must be populated."""
    assert db_session.query(ApprovedSource).count() >= 35
    assert db_session.query(LearningResource).count() >= 25
