"""YouTube Data API v3 integration and curated fallback search service."""

import os
import re
from typing import Optional
from urllib.parse import quote_plus
import httpx
from sqlalchemy.orm import Session

from app.models import AppSetting, VideoItem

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
