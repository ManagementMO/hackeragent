"""Playwright browser lifecycle management for detail page scraping.

Provides BrowserManager as an async context manager that creates
a headless Chromium browser with stealth patches for anti-bot evasion.
"""

from __future__ import annotations

from typing import Self

import structlog
from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright

logger = structlog.get_logger(__name__)


class BrowserManager:
    """Manages Playwright browser lifecycle.

    Creates a headless Chromium browser with stealth patches on entry,
    closes all resources on exit.

    Usage:
        async with BrowserManager() as manager:
            page = await manager.new_page()
            await page.goto("https://example.com")
    """

    def __init__(self) -> None:
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

    async def __aenter__(self) -> Self:
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
        self._context = await self._browser.new_context()

        # Apply stealth patches if available
        try:
            from playwright_stealth import stealth_async

            await stealth_async(self._context)
            logger.info("browser_stealth_applied")
        except ImportError:
            logger.warning("playwright_stealth_not_available", hint="Install playwright-stealth for anti-bot evasion")

        logger.info("browser_started", headless=True)
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        logger.info("browser_stopped")

    async def new_page(self) -> Page:
        """Create a new page within the browser context.

        Returns:
            A new Playwright Page instance.

        Raises:
            RuntimeError: If the browser is not started.
        """
        if self._context is None:
            raise RuntimeError("Browser not started. Use as async context manager.")
        return await self._context.new_page()
