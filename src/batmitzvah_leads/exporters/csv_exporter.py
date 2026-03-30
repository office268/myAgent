"""CSV exporter with UTF-8 BOM for Israeli Excel compatibility."""

import csv
from pathlib import Path

from batmitzvah_leads.models.lead import Lead

_HEADERS = [
    "id", "name", "phone", "phone_normalized", "email",
    "facebook_url", "instagram_handle",
    "event_location", "event_date",
    "score", "confidence",
    "source_platform", "source_url",
    "raw_snippet", "discovered_at", "run_id",
]


def export_csv(leads: list[Lead], output_path: str) -> None:
    """
    Export leads to CSV with UTF-8 BOM encoding.
    BOM ensures Hebrew displays correctly in Excel on Israeli Windows systems.
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=_HEADERS, extrasaction="ignore")
        writer.writeheader()
        for lead in leads:
            writer.writerow({
                "id": lead.id,
                "name": lead.name or "",
                "phone": lead.phone or "",
                "phone_normalized": lead.phone_normalized or "",
                "email": lead.email or "",
                "facebook_url": lead.facebook_url or "",
                "instagram_handle": lead.instagram_handle or "",
                "event_location": lead.event_location or "",
                "event_date": lead.event_date or "",
                "score": lead.score,
                "confidence": lead.confidence,
                "source_platform": lead.source_platform,
                "source_url": lead.source_url,
                "raw_snippet": lead.raw_snippet,
                "discovered_at": lead.discovered_at.isoformat() if lead.discovered_at else "",
                "run_id": lead.run_id,
            })
