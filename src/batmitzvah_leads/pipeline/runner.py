"""Main pipeline orchestrator — initializes graph and streams events."""

from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

from batmitzvah_leads.agent.graph import build_graph
from batmitzvah_leads.agent.state import AgentState
from batmitzvah_leads.config import settings
from batmitzvah_leads.exporters.csv_exporter import export_csv
from batmitzvah_leads.exporters.json_exporter import export_json
from batmitzvah_leads.memory.lead_store import LeadStore

logger = logging.getLogger(__name__)
console = Console()


class LeadFinderPipeline:
    def __init__(
        self,
        target_leads: int = 50,
        location_filter: str = "",
        max_iterations: int = 3,
        human_review: bool = False,
        llm_provider: str = "anthropic",
        llm_model: str = "",
        llm_api_key: str = "",
    ):
        self.target_leads = target_leads
        self.location_filter = location_filter
        self.max_iterations = max_iterations
        self.human_review = human_review or settings.human_review_enabled
        self.llm_provider = llm_provider
        self.llm_model = llm_model or settings.claude_model
        self.llm_api_key = llm_api_key
        self._run_id: Optional[str] = None
        self._store = LeadStore()

    async def run(self) -> dict:
        """Execute a full lead-finding run. Returns summary dict."""
        settings.ensure_data_dirs()

        # Fresh run mode: wipe the leads DB so each run starts clean.
        # Enables prompt refinement — run → check → tweak → run again → compare.
        if settings.fresh_run:
            db_path = Path(settings.leads_db_path)
            if db_path.exists():
                db_path.unlink()
            # Re-create store after wiping (recreates schema)
            self._store = LeadStore()

        self._run_id = str(uuid.uuid4())
        run_id = self._run_id

        console.print(f"\n[bold green]Starting lead finder run[/bold green] [dim]{run_id}[/dim]")
        console.print(f"Target: [cyan]{self.target_leads}[/cyan] leads "
                      f"| Location: [cyan]{self.location_filter or 'Israel-wide'}[/cyan] "
                      f"| Max iterations: [cyan]{self.max_iterations}[/cyan]\n")

        graph = build_graph(human_review=self.human_review)
        thread_config = {"configurable": {"thread_id": run_id}}

        initial_state: AgentState = {
            "messages": [],
            "search_queries": [],
            "iteration": 0,
            "max_iterations": self.max_iterations,
            "location_filter": self.location_filter,
            "raw_search_results": [],
            "scrape_file_paths": [],
            "extracted_leads": [],
            "scored_leads": [],
            "persisted_count": 0,
            "reflection_notes": "",
            "should_continue": True,
            "run_id": run_id,
            "target_leads": self.target_leads,
            "llm_provider": self.llm_provider,
            "llm_model": self.llm_model,
            "llm_api_key": self.llm_api_key,
        }

        final_state: Optional[AgentState] = None

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Running agent...", total=None)

            async for event in graph.astream_events(
                initial_state,
                config=thread_config,
                version="v2",
            ):
                kind = event.get("event", "")
                name = event.get("name", "")

                if kind == "on_chain_start" and name in {
                    "plan_queries", "batch_search", "chunk_filter",
                    "deep_scrape", "extract_leads", "score_and_deduplicate",
                    "persist_leads", "reflect",
                }:
                    progress.update(task, description=f"[cyan]{name}[/cyan]...")
                    logger.info("▶ node: %s", name)

                elif kind == "on_chain_end" and name == "persist_leads":
                    data = event.get("data", {})
                    output = data.get("output", {})
                    count = output.get("persisted_count", 0)
                    logger.info("✓ Persisted leads so far: %d", count)
                    console.print(f"  [green]✓ Persisted leads so far: {count}[/green]")

                # Human review interrupt
                elif kind == "on_chain_end" and name == "__interrupt__":
                    console.print("\n[yellow]Human review mode — pausing before export.[/yellow]")
                    await self._human_review_prompt(run_id, thread_config, graph)
                    break

            # Get final state
            snapshot = graph.get_state(thread_config)
            if snapshot and snapshot.values:
                final_state = snapshot.values

        persisted = final_state.get("persisted_count", 0) if final_state else 0
        console.print(f"\n[bold green]Run complete:[/bold green] {persisted} new leads saved.\n")

        return {
            "run_id": run_id,
            "persisted_count": persisted,
            "location_filter": self.location_filter,
        }

    async def _human_review_prompt(self, run_id: str, config: dict, graph) -> None:
        """CLI-based human review before export."""
        leads = self._store.get_by_run(run_id)
        console.print(f"\nTop 10 leads found ({len(leads)} total):")
        for i, lead in enumerate(leads[:10], 1):
            console.print(
                f"  {i}. [cyan]{lead.name or 'Unknown'}[/cyan] "
                f"| {lead.event_location or '?'} | score={lead.score} "
                f"| {lead.phone or lead.email or 'no contact'}"
            )
        answer = input("\nProceed with export? [y/N]: ").strip().lower()
        if answer == "y":
            graph.update_state(config, {}, as_node="export")
            async for _ in graph.astream(None, config=config):
                pass

    def export_csv(self, output_path: str, min_score: float = 0.0) -> int:
        leads = self._store.get_by_run(self._run_id or "")
        filtered = [l for l in leads if l.score >= min_score]
        export_csv(filtered, output_path)
        return len(filtered)

    def export_json(self, output_path: str, min_score: float = 0.0) -> int:
        leads = self._store.get_by_run(self._run_id or "")
        filtered = [l for l in leads if l.score >= min_score]
        export_json(filtered, output_path)
        return len(filtered)


async def _main():
    """Async entry point (used by run_once.py)."""
    import argparse
    parser = argparse.ArgumentParser(description="Run bat mitzvah leads agent")
    parser.add_argument("--target", type=int, default=50)
    parser.add_argument("--location", type=str, default="")
    parser.add_argument("--max-iter", type=int, default=3)
    parser.add_argument("--export", choices=["csv", "json", "both", "none"], default="csv")
    parser.add_argument("--min-score", type=float, default=30.0)
    args = parser.parse_args()

    pipeline = LeadFinderPipeline(
        target_leads=args.target,
        location_filter=args.location,
        max_iterations=args.max_iter,
    )
    result = await pipeline.run()
    run_id = result["run_id"]

    if args.export in ("csv", "both"):
        path = f"data/leads_{run_id[:8]}.csv"
        count = pipeline.export_csv(path, min_score=args.min_score)
        console.print(f"CSV exported: [cyan]{path}[/cyan] ({count} leads)")

    if args.export in ("json", "both"):
        path = f"data/leads_{run_id[:8]}.json"
        count = pipeline.export_json(path, min_score=args.min_score)
        console.print(f"JSON exported: [cyan]{path}[/cyan] ({count} leads)")


def main():
    asyncio.run(_main())
