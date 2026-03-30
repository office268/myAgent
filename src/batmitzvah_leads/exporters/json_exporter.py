"""JSON exporter with full fidelity (ensure_ascii=False for Hebrew)."""

import json
from pathlib import Path

from batmitzvah_leads.models.lead import Lead


def export_json(leads: list[Lead], output_path: str) -> None:
    """Export leads as JSON array. ensure_ascii=False preserves Hebrew characters."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    data = [lead.model_dump(mode="json") for lead in leads]
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
