"""GET /api/export/csv  GET /api/export/json"""

import os
import tempfile
from typing import Optional

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from batmitzvah_leads.exporters.csv_exporter import export_csv
from batmitzvah_leads.exporters.json_exporter import export_json
from batmitzvah_leads.memory.lead_store import LeadStore

router = APIRouter()


def _filtered_leads(min_score: float, platform: Optional[str], city: Optional[str]):
    store = LeadStore()
    leads = store.get_all(min_score=min_score)
    if platform and platform != "הכל":
        leads = [l for l in leads if l.source_platform == platform]
    if city:
        leads = [l for l in leads if city.lower() in (l.event_location or "").lower()]
    return leads


@router.get("/export/csv")
async def export_leads_csv(
    min_score: float = Query(0.0),
    platform: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
):
    leads = _filtered_leads(min_score, platform, city)
    tmp = tempfile.NamedTemporaryFile(suffix=".csv", delete=False)
    tmp.close()
    export_csv(leads, tmp.name)
    return FileResponse(
        tmp.name,
        media_type="text/csv; charset=utf-8-sig",
        filename="leads_batmitzvah.csv",
    )


@router.get("/export/json")
async def export_leads_json(
    min_score: float = Query(0.0),
    platform: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
):
    leads = _filtered_leads(min_score, platform, city)
    tmp = tempfile.NamedTemporaryFile(suffix=".json", delete=False)
    tmp.close()
    export_json(leads, tmp.name)
    return FileResponse(
        tmp.name,
        media_type="application/json",
        filename="leads_batmitzvah.json",
    )
