"""Raw HTML snapshot storage for debugging and re-parsing.

Stores snapshots on the filesystem organized by hackathon slug
and date. Enables re-extraction of data when selectors change
without re-scraping.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import structlog

logger = structlog.get_logger(__name__)


def save_snapshot(html: str, hackathon_slug: str, snapshot_dir: str) -> str:
    """Save raw HTML to the filesystem.

    Creates directory structure: {snapshot_dir}/{slug}/{YYYY-MM-DD}.html

    Args:
        html: Raw HTML content to save.
        hackathon_slug: Hackathon identifier (URL slug).
        snapshot_dir: Base directory for snapshot storage.

    Returns:
        Absolute path to the saved snapshot file.
    """
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    slug_dir = Path(snapshot_dir) / hackathon_slug
    slug_dir.mkdir(parents=True, exist_ok=True)

    file_path = slug_dir / f"{today}.html"
    file_path.write_text(html, encoding="utf-8")

    path_str = str(file_path)
    logger.info(
        "snapshot_saved",
        hackathon_slug=hackathon_slug,
        path=path_str,
        size_bytes=len(html),
    )

    return path_str


def load_snapshot(hackathon_slug: str, snapshot_dir: str) -> str | None:
    """Load the most recent snapshot HTML for a hackathon.

    Args:
        hackathon_slug: Hackathon identifier (URL slug).
        snapshot_dir: Base directory for snapshot storage.

    Returns:
        HTML content string, or None if no snapshot exists.
    """
    slug_dir = Path(snapshot_dir) / hackathon_slug

    if not slug_dir.exists():
        return None

    # Find the most recent .html file (sorted by filename = date)
    html_files = sorted(slug_dir.glob("*.html"), reverse=True)

    if not html_files:
        return None

    latest = html_files[0]
    html = latest.read_text(encoding="utf-8")

    logger.info(
        "snapshot_loaded",
        hackathon_slug=hackathon_slug,
        path=str(latest),
        size_bytes=len(html),
    )

    return html
