"""GET /api/leads, GET /api/leads/stats, DELETE /api/leads"""

import shutil
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from batmitzvah_leads.config import settings
from batmitzvah_leads.memory.lead_store import LeadStore

router = APIRouter()


def _get_store() -> LeadStore:
    settings.ensure_data_dirs()
    return LeadStore()


@router.get("/leads")
async def get_leads(
    min_score: float = Query(0.0),
    platform: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
    has_phone: bool = Query(False),
    limit: int = Query(500),
):
    store = _get_store()
    leads = store.get_all(min_score=min_score)

    if platform and platform != "הכל":
        leads = [l for l in leads if l.source_platform == platform]
    if city:
        leads = [l for l in leads if city.lower() in (l.event_location or "").lower()]
    if has_phone:
        leads = [l for l in leads if l.phone_normalized or l.phone]

    leads = leads[:limit]
    return [l.model_dump(mode="json") for l in leads]


@router.get("/leads/stats")
async def get_stats():
    store = _get_store()
    leads = store.get_all()
    total = len(leads)
    with_phone = sum(1 for l in leads if l.phone_normalized or l.phone)
    avg_score = round(sum(l.score for l in leads) / total, 1) if total else 0
    unique_cities = len({l.event_location for l in leads if l.event_location})

    by_platform: dict[str, int] = {}
    by_city: dict[str, int] = {}
    score_buckets: dict[str, int] = {"0-30": 0, "30-50": 0, "50-70": 0, "70-100": 0}

    for l in leads:
        by_platform[l.source_platform] = by_platform.get(l.source_platform, 0) + 1
        if l.event_location:
            by_city[l.event_location] = by_city.get(l.event_location, 0) + 1
        if l.score < 30:
            score_buckets["0-30"] += 1
        elif l.score < 50:
            score_buckets["30-50"] += 1
        elif l.score < 70:
            score_buckets["50-70"] += 1
        else:
            score_buckets["70-100"] += 1

    top_cities = dict(sorted(by_city.items(), key=lambda x: x[1], reverse=True)[:10])

    return {
        "total": total,
        "with_phone": with_phone,
        "avg_score": avg_score,
        "unique_cities": unique_cities,
        "by_platform": by_platform,
        "top_cities": top_cities,
        "score_buckets": score_buckets,
    }


@router.delete("/leads")
async def delete_all_leads():
    """Delete all leads — used for fresh prompt-refinement runs."""
    db = Path(settings.leads_db_path)
    if db.exists():
        db.unlink()
    # Recreate empty DB
    LeadStore()
    return {"deleted": True}
