"""Tests for LeadStore CRUD and deduplication."""

import pytest
import tempfile
import os

from batmitzvah_leads.memory.lead_store import LeadStore
from batmitzvah_leads.models.lead import Lead


@pytest.fixture
def temp_store():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    store = LeadStore(db_path=db_path)
    yield store
    os.unlink(db_path)


def make_lead(**kwargs) -> Lead:
    defaults = dict(
        name="רחל כהן",
        phone="054-1234567",
        event_location="תל אביב",
        source_url="https://ynet.co.il/123",
        source_platform="ynet",
        confidence=0.9,
        run_id="test",
    )
    defaults.update(kwargs)
    lead = Lead(**defaults)
    lead.compute_hashes()
    return lead


def test_upsert_new_lead(temp_store):
    lead = make_lead()
    result = temp_store.upsert(lead)
    assert result is True
    assert temp_store.count() == 1


def test_upsert_duplicate_content_hash(temp_store):
    lead = make_lead()
    temp_store.upsert(lead)
    # Same lead again
    result = temp_store.upsert(lead)
    assert result is False
    assert temp_store.count() == 1


def test_upsert_duplicate_phone(temp_store):
    lead1 = make_lead(source_url="https://ynet.co.il/111")
    lead2 = make_lead(source_url="https://walla.co.il/222", name="Different Name")
    lead1.compute_hashes()
    lead2.compute_hashes()

    # Both have the same phone "054-1234567"
    from batmitzvah_leads.tools.phone_validator import normalize_israeli_phone
    lead1.phone_normalized = normalize_israeli_phone("054-1234567")
    lead2.phone_normalized = normalize_israeli_phone("054-1234567")
    lead1.compute_hashes()
    lead2.compute_hashes()

    temp_store.upsert(lead1)
    result = temp_store.upsert(lead2)
    assert result is False  # phone anchor dedup
    assert temp_store.count() == 1


def test_get_by_run(temp_store):
    lead = make_lead(run_id="run-abc")
    temp_store.upsert(lead)
    results = temp_store.get_by_run("run-abc")
    assert len(results) == 1
    assert results[0].name == "רחל כהן"


def test_delete_old_leads(temp_store):
    from datetime import datetime, timedelta
    lead = make_lead()
    lead.discovered_at = datetime.utcnow() - timedelta(days=200)
    temp_store.upsert(lead)
    assert temp_store.count() == 1
    deleted = temp_store.delete_old_leads(retention_days=180)
    assert deleted == 1
    assert temp_store.count() == 0
