"""SerpAPI fallback search — used when Tavily has no results or for supplemental data."""

import logging
from typing import Optional

from tenacity import retry, stop_after_attempt, wait_exponential

from batmitzvah_leads.config import settings
from batmitzvah_leads.models.search import SearchResult
from batmitzvah_leads.tools.tavily_search import _detect_platform

logger = logging.getLogger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def _serp_raw(query: str, num: int = 10) -> list[dict]:
    from serpapi import GoogleSearch  # lazy import
    search = GoogleSearch({
        "q": query,
        "api_key": settings.serpapi_key,
        "num": num,
        "gl": "il",           # Israel geo
        "hl": "iw",           # Hebrew language
        "google_domain": "google.co.il",
    })
    return search.get_dict().get("organic_results", [])


def serp_search(query: str, num: int = 10) -> list[SearchResult]:
    """
    Fallback search via SerpAPI (Google).
    Use when Tavily returns no results or for social media URL discovery.
    """
    if not settings.serpapi_key:
        logger.debug("SerpAPI key not configured, skipping.")
        return []
    try:
        raw = _serp_raw(query, num)
    except Exception as exc:
        logger.warning("SerpAPI search failed for query %r: %s", query, exc)
        return []

    results = []
    for item in raw:
        url = item.get("link", "")
        results.append(SearchResult(
            query=query,
            url=url,
            title=item.get("title", ""),
            snippet=item.get("snippet", ""),
            raw_content=item.get("snippet", ""),
            source_platform=_detect_platform(url),
            score=0.5,
        ))
    return results
