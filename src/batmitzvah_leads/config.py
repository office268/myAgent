"""Central configuration — loaded once at import time via Pydantic Settings."""

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Base directory for all data files.
# On Railway: set DATA_DIR env var (or leave as /tmp which is ephemeral by design).
# Locally: defaults to /tmp/batmitzvah_leads (cleared on reboot).
_DATA_BASE = os.getenv("DATA_DIR", "/tmp/batmitzvah_leads")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # LLM
    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-4-6"

    # Search APIs
    tavily_api_key: str = ""
    serpapi_key: str = ""

    # Storage — all under DATA_DIR so Railway filesystem is consistent
    leads_db_path: str = f"{_DATA_BASE}/leads.db"
    checkpoint_db_path: str = f"{_DATA_BASE}/checkpoints.db"
    chroma_persist_dir: str = f"{_DATA_BASE}/chroma"
    scrapes_dir: str = f"{_DATA_BASE}/scrapes"

    # Agent tuning
    max_search_queries: int = 20
    max_concurrent_searches: int = 5
    max_iterations: int = 3
    target_leads_per_run: int = 50
    min_lead_score: float = 30.0
    dedup_similarity_threshold: float = 0.85

    # Scraper
    playwright_timeout_ms: int = 30000
    scraper_max_pages: int = 20
    scraper_delay_seconds: float = 2.0

    # Human review
    human_review_enabled: bool = False

    # Fresh run mode — wipe leads DB at the start of every run so each run
    # starts clean. Ideal for prompt refinement and result comparison.
    # Set FRESH_RUN=false in .env to retain leads across runs.
    fresh_run: bool = True

    # Data retention (used only when fresh_run=False)
    lead_retention_days: int = 180

    def ensure_data_dirs(self) -> None:
        """Create data directories if they don't exist."""
        for path_str in [self.leads_db_path, self.scrapes_dir]:
            Path(path_str).parent.mkdir(parents=True, exist_ok=True)
        Path(self.scrapes_dir).mkdir(parents=True, exist_ok=True)


settings = Settings()
