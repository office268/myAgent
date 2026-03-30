"""Models for search queries and raw search results."""

from typing import Optional

from pydantic import BaseModel


class SearchQuery(BaseModel):
    query: str
    category: str = "general"  # "direct_hebrew"|"forum"|"social"|"temporal"|"adjacent"|"hot_leads"
    language: str = "he"        # "he"|"en"|"mixed"
    priority: int = 5           # 1 (highest) – 10 (lowest)


class SearchResult(BaseModel):
    query: str
    url: str
    title: str = ""
    snippet: str = ""
    raw_content: str = ""       # Full page content from Tavily advanced mode
    source_platform: str = "other"
    score: float = 0.0          # Tavily relevance score
    published_date: Optional[str] = None


class ScrapeTarget(BaseModel):
    url: str
    source_platform: str
    file_path: str = ""         # Path to saved HTML file (set after scraping)


class ChunkFilterResult(BaseModel):
    url: str
    relevant_chunks: list[str]  # Filtered text chunks containing lead signals
    total_chunks: int = 0
    kept_chunks: int = 0
