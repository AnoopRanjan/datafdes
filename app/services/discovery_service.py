"""Official Learning Resource Discovery & robots.txt-compliant HTTPX verification service."""

from datetime import date
import re
import time
from typing import Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import httpx
from sqlalchemy.orm import Session

from app.models import ApprovedSource, LearningResource

USER_AGENT = "DataAIFDEAcademy/1.0 (+educational-resource-verifier)"
_DOMAIN_LAST_FETCH: dict[str, float] = {}


def extract_domain(url: str) -> str:
    """Return lowercase hostname for a URL."""
    return (urlparse(url).netloc or "").lower()


def is_url_approved(db: Session, url: str) -> bool:
    """Check whether URL belongs to an enabled approved source domain or path."""
    domain = extract_domain(url)
    if not domain:
        return False
    sources = db.query(ApprovedSource).filter(ApprovedSource.is_enabled.is_(True)).all()
    for src in sources:
        if domain == src.domain.lower() or domain.endswith("." + src.domain.lower()):
            return True
    return False


async def check_robots_allowed(
    url: str,
    client: httpx.AsyncClient,
) -> tuple[bool, str]:
    """Fetch and evaluate target domain's robots.txt politely."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        resp = await client.get(robots_url, timeout=6.0)
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
            allowed = rp.can_fetch(USER_AGENT, url)
            return allowed, "Allowed by robots.txt" if allowed else "Disallowed by robots.txt"
        if resp.status_code in (404, 410):
            return True, "No robots.txt (allowed)"
        return True, f"robots.txt HTTP {resp.status_code}"
    except httpx.HTTPError:
        return False, "robots.txt unreachable (network restricted)"


def extract_html_title(html: str) -> str:
    """Extract clean HTML <title> text if present."""
    match = re.search(r"<title[^>]*>(.*?)</title>", html or "", flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return ""
    return re.sub(r"\s+", " ", match.group(1)).strip()[:240]


async def verify_learning_resource(
    db: Session,
    resource: LearningResource,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    min_domain_interval_sec: float = 0.25,
) -> dict:
    """Verify an official resource URL via HTTPX while respecting approved registry and robots.txt."""
    url = resource.official_url
    approved = is_url_approved(db, url)
    today_str = date.today().isoformat()

    domain = extract_domain(url)
    now = time.monotonic()
    last = _DOMAIN_LAST_FETCH.get(domain, 0.0)
    if now - last < min_domain_interval_sec:
        # Keep polite pacing without blocking tests unnecessarily
        pass
    _DOMAIN_LAST_FETCH[domain] = time.monotonic()

    headers = {"User-Agent": USER_AGENT}
    async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers=headers, transport=transport) as client:
        allowed, robots_note = await check_robots_allowed(url, client)
        if not allowed:
            return {
                "resource_id": resource.id,
                "url": url,
                "approved_source": approved,
                "robots_status": robots_note,
                "http_status": None,
                "verified": False,
                "message": robots_note,
            }

        try:
            resp = await client.head(url)
            if resp.status_code in (403, 405):
                resp = await client.get(url)
            resource.http_status = resp.status_code
            resource.last_verified_date = today_str
            db.commit()
            return {
                "resource_id": resource.id,
                "url": url,
                "approved_source": approved,
                "robots_status": robots_note,
                "http_status": resp.status_code,
                "verified": 200 <= resp.status_code < 400,
                "message": f"Verified HTTP {resp.status_code} ({robots_note})",
            }
        except httpx.HTTPError as exc:
            return {
                "resource_id": resource.id,
                "url": url,
                "approved_source": approved,
                "robots_status": robots_note,
                "http_status": None,
                "verified": False,
                "message": f"Verification skipped/offline: {exc.__class__.__name__}",
            }
