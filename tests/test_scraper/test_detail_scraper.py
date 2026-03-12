"""Tests for the detail scraper and snapshot storage."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bs4 import BeautifulSoup


SAMPLE_HTML = """<!DOCTYPE html>
<html>
<head>
  <title>Test Hackathon</title>
  <script type="application/ld+json">
  {
    "@type": "Event",
    "name": "Test Hackathon",
    "startDate": "2026-01-15T00:00:00Z",
    "endDate": "2026-02-28T23:59:59Z"
  }
  </script>
</head>
<body>
  <div id="challenge-description">
    <p>This is a test hackathon description.</p>
  </div>
  <div class="judging-criteria">
    <div class="criterion">
      <h6>Innovation</h6>
      <span class="weight">40%</span>
      <p>How innovative is it?</p>
    </div>
  </div>
</body>
</html>"""


class TestScrapeDetailPage:
    """Tests for scrape_detail_page function."""

    @pytest.mark.asyncio
    async def test_scrape_detail_page_returns_html_and_soup(self):
        """scrape_detail_page returns (html_str, BeautifulSoup) tuple."""
        from hackeragent.scraper.detail_scraper import scrape_detail_page

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.content = AsyncMock(return_value=SAMPLE_HTML)

        html, soup = await scrape_detail_page(
            mock_page, "https://test.devpost.com", delay_range=(0.0, 0.0)
        )

        assert html == SAMPLE_HTML
        assert isinstance(soup, BeautifulSoup)
        assert soup.find("title").text == "Test Hackathon"

    @pytest.mark.asyncio
    async def test_scrape_detail_page_calls_goto_with_networkidle(self):
        """Verifies page.goto is called with networkidle wait."""
        from hackeragent.scraper.detail_scraper import scrape_detail_page

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.content = AsyncMock(return_value=SAMPLE_HTML)

        await scrape_detail_page(
            mock_page, "https://test.devpost.com", delay_range=(0.0, 0.0)
        )

        mock_page.goto.assert_called_once()
        call_args = mock_page.goto.call_args
        assert call_args[0][0] == "https://test.devpost.com"
        assert call_args[1].get("wait_until") == "networkidle"


class TestScrapeHackathonTabs:
    """Tests for scrape_hackathon_tabs function."""

    @pytest.mark.asyncio
    async def test_scrape_hackathon_tabs_returns_dict_of_soups(self):
        """scrape_hackathon_tabs navigates tabs and returns dict of soups."""
        from hackeragent.scraper.detail_scraper import scrape_hackathon_tabs

        overview_html = "<html><body><div>Overview content</div></body></html>"
        rules_html = "<html><body><div>Rules content</div></body></html>"
        sponsors_html = "<html><body><div>Sponsors content</div></body></html>"

        html_pages = [overview_html, rules_html, sponsors_html]

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.content = AsyncMock(side_effect=html_pages)

        result = await scrape_hackathon_tabs(
            mock_page, "https://test.devpost.com", delay_range=(0.0, 0.0)
        )

        assert "overview" in result
        assert "rules" in result
        assert "sponsors_prizes" in result
        assert isinstance(result["overview"], BeautifulSoup)
        assert isinstance(result["rules"], BeautifulSoup)
        assert isinstance(result["sponsors_prizes"], BeautifulSoup)

    @pytest.mark.asyncio
    async def test_scrape_hackathon_tabs_navigates_correct_urls(self):
        """Verifies correct URLs are navigated for each tab."""
        from hackeragent.scraper.detail_scraper import scrape_hackathon_tabs

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.content = AsyncMock(return_value="<html></html>")

        await scrape_hackathon_tabs(
            mock_page, "https://test.devpost.com", delay_range=(0.0, 0.0)
        )

        # Should have navigated to 3 URLs
        assert mock_page.goto.call_count == 3
        urls = [call[0][0] for call in mock_page.goto.call_args_list]
        assert "https://test.devpost.com" in urls
        assert "https://test.devpost.com/rules" in urls
        assert "https://test.devpost.com/details/sponsors" in urls


class TestSnapshotStorage:
    """Tests for save_snapshot and load_snapshot."""

    def test_save_snapshot_creates_file(self):
        """save_snapshot writes HTML to the correct path."""
        from hackeragent.scraper.snapshots import save_snapshot

        with tempfile.TemporaryDirectory() as tmpdir:
            path = save_snapshot(SAMPLE_HTML, "test-hack", tmpdir)

            assert os.path.exists(path)
            with open(path) as f:
                assert f.read() == SAMPLE_HTML

    def test_save_snapshot_creates_directories(self):
        """save_snapshot creates subdirectories if they don't exist."""
        from hackeragent.scraper.snapshots import save_snapshot

        with tempfile.TemporaryDirectory() as tmpdir:
            snapshot_dir = os.path.join(tmpdir, "nested", "snapshots")
            path = save_snapshot(SAMPLE_HTML, "test-hack", snapshot_dir)

            assert os.path.exists(path)
            # Check the directory structure
            assert "test-hack" in path

    def test_save_snapshot_path_contains_date(self):
        """save_snapshot path includes a date stamp."""
        from hackeragent.scraper.snapshots import save_snapshot

        import re
        with tempfile.TemporaryDirectory() as tmpdir:
            path = save_snapshot(SAMPLE_HTML, "test-hack", tmpdir)
            # Path should contain a date in YYYY-MM-DD format
            assert re.search(r"\d{4}-\d{2}-\d{2}", path)

    def test_load_snapshot_returns_html(self):
        """load_snapshot returns the most recent snapshot HTML."""
        from hackeragent.scraper.snapshots import save_snapshot, load_snapshot

        with tempfile.TemporaryDirectory() as tmpdir:
            save_snapshot(SAMPLE_HTML, "test-hack", tmpdir)
            loaded = load_snapshot("test-hack", tmpdir)

            assert loaded == SAMPLE_HTML

    def test_load_snapshot_returns_none_when_missing(self):
        """load_snapshot returns None when no snapshot exists."""
        from hackeragent.scraper.snapshots import load_snapshot

        with tempfile.TemporaryDirectory() as tmpdir:
            loaded = load_snapshot("nonexistent-hack", tmpdir)
            assert loaded is None

    def test_save_and_load_roundtrip(self):
        """Full round-trip: save then load returns identical HTML."""
        from hackeragent.scraper.snapshots import save_snapshot, load_snapshot

        test_html = "<html><body><p>Round trip test</p></body></html>"
        with tempfile.TemporaryDirectory() as tmpdir:
            save_snapshot(test_html, "roundtrip-hack", tmpdir)
            loaded = load_snapshot("roundtrip-hack", tmpdir)
            assert loaded == test_html
