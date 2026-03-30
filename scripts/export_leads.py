#!/usr/bin/env python3
"""
CLI tool to export leads from the database.

Usage:
    python scripts/export_leads.py --format csv
    python scripts/export_leads.py --format json --min-score 40 --run-id <uuid>
    python scripts/export_leads.py --format both --min-score 30 --output data/export
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from rich.console import Console
from rich.table import Table

from batmitzvah_leads.exporters.csv_exporter import export_csv
from batmitzvah_leads.exporters.json_exporter import export_json
from batmitzvah_leads.memory.lead_store import LeadStore

console = Console()


def main():
    parser = argparse.ArgumentParser(description="Export bat mitzvah photography leads")
    parser.add_argument("--format", choices=["csv", "json", "both", "print"], default="csv")
    parser.add_argument("--min-score", type=float, default=0.0)
    parser.add_argument("--run-id", type=str, default="")
    parser.add_argument("--output", type=str, default="data/export")
    parser.add_argument("--top", type=int, default=0, help="Show only top N leads")
    args = parser.parse_args()

    store = LeadStore()

    if args.run_id:
        leads = store.get_by_run(args.run_id)
    else:
        leads = store.get_all(min_score=args.min_score)

    leads = [l for l in leads if l.score >= args.min_score]
    if args.top:
        leads = leads[:args.top]

    console.print(f"\n[bold]Found {len(leads)} leads[/bold] (min_score={args.min_score})\n")

    if args.format == "print":
        _print_table(leads)
        return

    base = args.output
    if args.format in ("csv", "both"):
        path = f"{base}.csv"
        export_csv(leads, path)
        console.print(f"[green]CSV exported:[/green] {path} ({len(leads)} leads)")

    if args.format in ("json", "both"):
        path = f"{base}.json"
        export_json(leads, path)
        console.print(f"[green]JSON exported:[/green] {path} ({len(leads)} leads)")


def _print_table(leads):
    table = Table(title="Bat Mitzvah Photography Leads", show_lines=True)
    table.add_column("#", style="dim", width=4)
    table.add_column("Name", style="cyan", min_width=15)
    table.add_column("Phone", style="green", min_width=14)
    table.add_column("Location", min_width=12)
    table.add_column("Event Date", min_width=12)
    table.add_column("Score", justify="right", width=6)
    table.add_column("Source", width=10)
    table.add_column("Snippet", max_width=40)

    for i, lead in enumerate(leads, 1):
        table.add_row(
            str(i),
            lead.name or "–",
            lead.phone_normalized or lead.phone or "–",
            lead.event_location or "–",
            lead.event_date or "–",
            f"{lead.score:.0f}",
            lead.source_platform,
            (lead.raw_snippet or "")[:60],
        )
    console.print(table)


if __name__ == "__main__":
    main()
