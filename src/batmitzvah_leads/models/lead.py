"""Pydantic v2 models for leads."""

import hashlib
import unicodedata
from datetime import datetime
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


def _normalize_text(text: str) -> str:
    """Unicode NFC normalize + lowercase for consistent hashing."""
    return unicodedata.normalize("NFC", text).lower().strip()


class Lead(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))

    # Identity
    name: Optional[str] = None
    name_normalized: Optional[str] = None  # NFC-normalized for dedup

    # Contact
    phone: Optional[str] = None
    phone_normalized: Optional[str] = None  # +972XXXXXXXXX format
    email: Optional[str] = None
    facebook_url: Optional[str] = None
    instagram_handle: Optional[str] = None

    # Event details
    event_location: Optional[str] = None   # City in Israel
    event_date: Optional[str] = None       # "March 2025" or "Spring 2025"

    # Source
    source_url: str
    source_platform: str = "unknown"       # "ynet"|"walla"|"facebook"|"instagram"|"other"
    raw_snippet: str = ""                  # Up to 500 chars of original Hebrew text

    # Quality signals
    score: float = 0.0
    confidence: float = 0.0               # LLM extraction confidence 0–1

    # Metadata
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    run_id: str = ""

    # Dedup
    content_hash: str = ""                # SHA256 of normalized key fields
    phone_hash: Optional[str] = None      # SHA256 of normalized phone (primary dedup anchor)
    embedding_id: Optional[str] = None    # ChromaDB document ID
    is_duplicate: bool = False

    def compute_hashes(self) -> "Lead":
        """Compute content_hash and phone_hash. Call before persisting."""
        name_part = _normalize_text(self.name or "")
        phone_part = _normalize_text(self.phone_normalized or self.phone or "")
        url_part = _normalize_text(self.source_url)
        raw = f"{name_part}|{phone_part}|{url_part}"
        self.content_hash = hashlib.sha256(raw.encode()).hexdigest()

        if phone_part:
            self.phone_hash = hashlib.sha256(phone_part.encode()).hexdigest()

        if self.name:
            self.name_normalized = _normalize_text(self.name)

        return self

    def to_embedding_text(self) -> str:
        """Text representation for ChromaDB embedding — Hebrew-first."""
        parts = [
            self.name or "",
            self.event_location or "",
            self.raw_snippet[:200],
        ]
        return " ".join(p for p in parts if p)


class LeadBatch(BaseModel):
    leads: list[Lead]
    extraction_notes: str = ""


class LeadScore(BaseModel):
    lead_id: str
    score: float
    score_breakdown: dict[str, float] = Field(default_factory=dict)
