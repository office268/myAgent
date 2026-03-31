"""LangGraph AgentState — shared state contract for all graph nodes."""

from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # LLM conversation (append-only via add_messages reducer)
    messages: Annotated[list, add_messages]

    # Planning
    search_queries: list[str]           # Generated Hebrew+English query strings
    iteration: int                      # Current plan-execute loop count (0-based)
    max_iterations: int
    location_filter: str                # Optional city filter (e.g., "תל אביב")

    # Search results (raw — URLs and snippets only, no full HTML)
    raw_search_results: list[dict]      # List of SearchResult dicts

    # Scrape targets — only file paths stored (not HTML content)
    scrape_file_paths: list[str]        # Paths to saved scrape JSON files

    # Processed leads
    extracted_leads: list[dict]         # Pre-dedup Lead dicts
    scored_leads: list[dict]            # Post-scoring Lead dicts
    persisted_count: int                # New leads written to DB this run

    # Reflection feedback
    reflection_notes: str               # LLM feedback for next planning iteration
    should_continue: bool               # Set by reflect node

    # LLM config — provider/model chosen by user in UI
    llm_provider: str                   # "anthropic" | "openai" | "google"
    llm_model: str                      # e.g. "claude-sonnet-4-6"
    llm_api_key: str                    # empty = use env var

    # Session metadata
    run_id: str                         # UUID for this specific run
    target_leads: int                   # Target number of quality leads
