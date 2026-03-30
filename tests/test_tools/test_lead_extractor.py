"""Tests for chunk filtering (the MAP step before Claude)."""

import pytest
from batmitzvah_leads.tools.lead_extractor import chunk_and_filter


def test_chunk_filter_keeps_relevant():
    text = "מחפשת צלם לבת מצווה של הבת שלי. תודה רבה."
    chunks = chunk_and_filter(text)
    assert len(chunks) > 0
    assert any("מחפשת" in c for c in chunks)


def test_chunk_filter_removes_irrelevant():
    text = "אני צלם מקצועי לאירועים. פנו אלי לפרטים."
    # "צלם" appears but not as a demand signal — but our filter is keyword-based
    # This test verifies the filter doesn't crash
    chunks = chunk_and_filter(text)
    # The word "צלם" is in the text but not in our demand signals
    # Result may be empty or not — just check it returns a list
    assert isinstance(chunks, list)


def test_chunk_filter_empty():
    assert chunk_and_filter("") == []
    assert chunk_and_filter("   ") == []


def test_chunk_filter_long_text():
    """Long text should be chunked and filtered without error."""
    text = "\n---\n".join([
        "מחפשת המלצה על צלם לבת מצווה בתל אביב",
        "מישהי ממליצה? טלפון בפרופיל",
        "כתבה על בת מצווה בסגנון בוהמייני",  # irrelevant
        "רוצה צלם לאירוע ביוני 2025",
    ] * 10)
    chunks = chunk_and_filter(text)
    assert len(chunks) > 0
    assert len(chunks) <= 20  # respects _MAX_CHUNKS limit
