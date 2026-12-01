"""Tests for YouTube Data API v3 integration, fallback mode, and HTTPX resource verifier."""

import json
import httpx
import pytest

from main import (
    AppSetting,
    LearningResource,
    classify_channel,
    is_url_approved,
    parse_iso8601_duration,
    search_youtube_videos,
    verify_learning_resource,
)


def test_channel_classification_and_duration_parser():
    assert classify_channel("Microsoft Azure") == "official"
    assert classify_channel("Databricks") == "official"
    assert classify_channel("John Savill's Technical Training") == "community"
    assert classify_channel("freeCodeCamp.org") == "community"
    assert parse_iso8601_duration("PT1H24M5S") == "1:24:05"
    assert parse_iso8601_duration("PT12M3S") == "12:03"


@pytest.mark.anyio
async def test_youtube_search_fallback_without_api_key(db_session):
    setting = db_session.get(AppSetting, "youtube_api_key")
    setting.value = ""
    db_session.commit()

    res = await search_youtube_videos(db_session, query="Fabric", result_type="video")
    assert res["mode"] == "curated_fallback"
    assert len(res["items"]) >= 1
    assert len(res["search_links"]) >= 2


@pytest.mark.anyio
async def test_youtube_search_live_api_mocked_httpx(db_session):
    setting = db_session.get(AppSetting, "youtube_api_key")
    setting.value = "TEST_YT_KEY"
    db_session.commit()

    def handler(request: httpx.Request) -> httpx.Response:
        if "youtube/v3/search" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "nextPageToken": "NEXT123",
                    "items": [
                        {
                            "id": {"kind": "youtube#video", "videoId": "abc12345678"},
                            "snippet": {
                                "title": "Microsoft Foundry Deep Dive",
                                "channelTitle": "Microsoft Azure",
                                "publishedAt": "2026-05-01T10:00:00Z",
                                "thumbnails": {"high": {"url": "https://i.ytimg.com/vi/abc12345678/hqdefault.jpg"}},
                            },
                        }
                    ],
                },
            )
        if "youtube/v3/videos" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "id": "abc12345678",
                            "contentDetails": {"duration": "PT42M15S"},
                            "status": {"embeddable": True},
                        }
                    ]
                },
            )
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    res = await search_youtube_videos(db_session, query="Microsoft Foundry", transport=transport)
    assert res["mode"] == "youtube_api_v3"
    assert res["next_page_token"] == "NEXT123"
    assert res["items"][0]["channel_classification"] == "official"
    assert res["items"][0]["duration"] == "42:15"
    assert res["items"][0]["embeddable"] is True


@pytest.mark.anyio
async def test_resource_verifier_respects_robots_txt(db_session):
    res = db_session.query(LearningResource).first()
    assert is_url_approved(db_session, res.official_url) is True

    def allow_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(200)

    result = await verify_learning_resource(
        db_session,
        res,
        transport=httpx.MockTransport(allow_handler),
        min_domain_interval_sec=0.0,
    )
    assert result["verified"] is True
    assert result["http_status"] == 200

    def disallow_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /\n")
        return httpx.Response(200)

    blocked = await verify_learning_resource(
        db_session,
        res,
        transport=httpx.MockTransport(disallow_handler),
        min_domain_interval_sec=0.0,
    )
    assert blocked["verified"] is False
    assert "Disallowed" in blocked["message"]
