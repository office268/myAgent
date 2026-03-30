"""
Playwright-based deep scraper for Israeli forums.

Rules:
- Only scrapes publicly accessible forum URLs (Ynet, Walla, Tapuz, Baby-Center, MomsIsrael).
- Does NOT scrape Facebook/Instagram directly (SERP snippets only).
- Uses playwright-stealth to avoid bot detection.
- Saves HTML to files; returns file paths (not raw HTML) to avoid State bloat.
- Respects robots.txt before crawling.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import urllib.robotparser
from pathlib import Path
from typing import Optional

from tenacity import retry, stop_after_attempt, wait_exponential

from batmitzvah_leads.config import settings

logger = logging.getLogger(__name__)

# Allowed domains for deep scraping (no Facebook/Instagram)
_ALLOWED_DOMAINS = {
    "ynet.co.il",
    "walla.co.il",
    "mako.co.il",
    "baby-center.co.il",
    "momsisrael.co.il",
    "tapuz.co.il",
    "forum.tapuz.co.il",
}

# CSS selectors for comment/post content across Israeli sites
_CONTENT_SELECTORS = [
    ".talkback-text",
    ".talkback",
    ".comment-body",
    ".post-content",
    ".forum-post",
    ".msg-content",
    "[data-testid='post_message']",
    "article",
    ".thread-content",
    ".community-post",
]

_robots_cache: dict[str, urllib.robotparser.RobotFileParser] = {}


def _is_allowed_domain(url: str) -> bool:
    for domain in _ALLOWED_DOMAINS:
        if domain in url:
            return True
    return False


def _check_robots(url: str) -> bool:
    """Return True if crawling is allowed per robots.txt."""
    from urllib.parse import urlparse
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    if base not in _robots_cache:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(f"{base}/robots.txt")
        try:
            rp.read()
        except Exception:
            pass
        _robots_cache[base] = rp
    return _robots_cache[base].can_fetch("*", url)


async def scrape_forum_thread(url: str, run_id: str = "default") -> Optional[dict]:
    """
    Scrape a forum thread. Returns dict with url, file_path, text_preview.
    Returns None if URL not allowed or robots.txt disallows.
    """
    if not _is_allowed_domain(url):
        logger.debug("Skipping non-allowed domain: %s", url)
        return None
    if not _check_robots(url):
        logger.debug("robots.txt disallows: %s", url)
        return None

    try:
        return await _do_scrape(url, run_id)
    except Exception as exc:
        logger.warning("Playwright scrape failed for %s: %s", url, exc)
        return None


@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=3, max=10))
async def _do_scrape(url: str, run_id: str) -> dict:
    from playwright.async_api import async_playwright

    try:
        from playwright_stealth import stealth_async
        _has_stealth = True
    except ImportError:
        _has_stealth = False
        logger.warning("playwright-stealth not installed; bot detection risk elevated.")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            locale="he-IL",
            timezone_id="Asia/Jerusalem",
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        page = await context.new_page()

        if _has_stealth:
            await stealth_async(page)

        await page.goto(
            url,
            wait_until="networkidle",
            timeout=settings.playwright_timeout_ms,
        )

        # Extract text from known content selectors
        content_parts = []
        for selector in _CONTENT_SELECTORS:
            elements = await page.query_selector_all(selector)
            for el in elements:
                text = await el.inner_text()
                if text and len(text.strip()) > 20:
                    content_parts.append(text.strip())

        if not content_parts:
            # Fallback: full body text
            body = await page.query_selector("body")
            if body:
                content_parts.append(await body.inner_text())

        full_text = "\n---\n".join(content_parts)
        await browser.close()

    # Save to file (not in State to avoid SQLite bloat)
    scrapes_dir = Path(settings.scrapes_dir) / run_id
    scrapes_dir.mkdir(parents=True, exist_ok=True)

    import xxhash
    url_hash = xxhash.xxh32(url.encode()).hexdigest()
    file_path = scrapes_dir / f"{url_hash}.json"

    payload = {
        "url": url,
        "text": full_text,
        "char_count": len(full_text),
    }
    file_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    # Politeness delay
    await asyncio.sleep(settings.scraper_delay_seconds)

    return {
        "url": url,
        "file_path": str(file_path),
        "text_preview": full_text[:300],
        "char_count": len(full_text),
    }


async def scrape_urls_batch(urls: list[str], run_id: str = "default") -> list[dict]:
    """Scrape a list of URLs sequentially (with delay) to avoid IP blocks."""
    results = []
    for url in urls[:settings.scraper_max_pages]:
        result = await scrape_forum_thread(url, run_id)
        if result:
            results.append(result)
    return results


def load_scraped_file(file_path: str) -> str:
    """Load saved scrape content from disk."""
    try:
        data = json.loads(Path(file_path).read_text(encoding="utf-8"))
        return data.get("text", "")
    except Exception:
        return ""
