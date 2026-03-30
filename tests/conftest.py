"""Pytest fixtures and shared test configuration."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from batmitzvah_leads.models.lead import Lead
from batmitzvah_leads.models.search import SearchResult


@pytest.fixture
def sample_lead():
    lead = Lead(
        name="רחל כהן",
        phone="054-1234567",
        email="rachel@example.com",
        event_location="תל אביב",
        event_date="יוני 2025",
        source_url="https://www.ynet.co.il/forums/thread/123",
        source_platform="ynet",
        raw_snippet="מחפשת צלם לבת מצווה של הבת שלי ביוני 2025 בתל אביב",
        confidence=0.9,
        run_id="test-run-001",
    )
    lead.compute_hashes()
    return lead


@pytest.fixture
def sample_search_results():
    return [
        SearchResult(
            query="מחפשת צלם לבת מצווה",
            url="https://www.ynet.co.il/forums/thread/123",
            title="המלצות לצלם בת מצווה",
            snippet="מחפשת צלם לבת מצווה של הבת שלי ביוני 2025",
            raw_content="מחפשת צלם לבת מצווה של הבת שלי ביוני 2025 בתל אביב. תודה!",
            source_platform="ynet",
            score=0.8,
        )
    ]


@pytest.fixture
def mock_tavily_client():
    client = MagicMock()
    client.search = AsyncMock(return_value={
        "results": [
            {
                "url": "https://www.ynet.co.il/forums/thread/123",
                "title": "המלצות לצלם",
                "content": "מחפשת צלם לבת מצווה",
                "raw_content": "מחפשת צלם לבת מצווה של הבת שלי ביוני 2025",
                "score": 0.8,
            }
        ]
    })
    return client
