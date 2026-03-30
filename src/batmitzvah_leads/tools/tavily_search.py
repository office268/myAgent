"""Async Tavily search tool with Hebrew domain prioritization."""

import asyncio
import logging
from typing import Optional

from langchain_core.tools import tool
from tenacity import retry, stop_after_attempt, wait_exponential

from batmitzvah_leads.config import settings
from batmitzvah_leads.models.search import SearchResult

logger = logging.getLogger(__name__)

# Israeli platforms to prioritize in search results
_ISRAELI_DOMAINS = [
    "ynet.co.il",
    "walla.co.il",
    "mako.co.il",
    "baby-center.co.il",
    "momsisrael.co.il",
    "tapuz.co.il",
    "forum.tapuz.co.il",
    "facebook.com",
    "instagram.com",
]

_semaphore: Optional[asyncio.Semaphore] = None


def _get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(settings.max_concurrent_searches)
    return _semaphore


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def _tavily_search_raw(query: str, max_results: int = 10) -> list[dict]:
    from tavily import AsyncTavilyClient  # lazy import
    client = AsyncTavilyClient(api_key=settings.tavily_api_key)
    response = await client.search(
        query=query,
        search_depth="advanced",
        include_raw_content=True,
        max_results=max_results,
        include_domains=_ISRAELI_DOMAINS,
    )
    return response.get("results", [])


async def tavily_search(query: str, max_results: int = 10) -> list[SearchResult]:
    """
    Search the web for bat mitzvah photography leads using Tavily.
    Supports Hebrew and English queries. Returns extracted page content.
    Rate-limited to MAX_CONCURRENT_SEARCHES concurrent calls.
    """
    async with _get_semaphore():
        try:
            raw = await _tavily_search_raw(query, max_results)
        except Exception as exc:
            logger.warning("Tavily search failed for query %r: %s", query, exc)
            return []

    results = []
    for item in raw:
        platform = _detect_platform(item.get("url", ""))
        results.append(SearchResult(
            query=query,
            url=item.get("url", ""),
            title=item.get("title", ""),
            snippet=item.get("content", "")[:500],
            raw_content=item.get("raw_content", "") or item.get("content", ""),
            source_platform=platform,
            score=float(item.get("score", 0.0)),
            published_date=item.get("published_date"),
        ))
    return results


async def tavily_search_batch(queries: list[str], max_results: int = 10) -> list[SearchResult]:
    """Run multiple Tavily searches concurrently."""
    tasks = [tavily_search(q, max_results) for q in queries]
    batches = await asyncio.gather(*tasks, return_exceptions=True)
    all_results: list[SearchResult] = []
    for batch in batches:
        if isinstance(batch, list):
            all_results.extend(batch)
        else:
            logger.warning("Search task raised: %s", batch)
    return all_results


def _detect_platform(url: str) -> str:
    url_lower = url.lower()
    if "ynet.co.il" in url_lower:
        return "ynet"
    if "walla.co.il" in url_lower:
        return "walla"
    if "mako.co.il" in url_lower:
        return "mako"
    if "baby-center.co.il" in url_lower:
        return "baby-center"
    if "momsisrael.co.il" in url_lower:
        return "momsisrael"
    if "tapuz.co.il" in url_lower:
        return "tapuz"
    if "facebook.com" in url_lower:
        return "facebook"
    if "instagram.com" in url_lower:
        return "instagram"
    return "other"
