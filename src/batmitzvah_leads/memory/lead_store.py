"""SQLAlchemy ORM + CRUD + 3-stage deduplication for leads."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    func,
    select,
)
from pathlib import Path

from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from batmitzvah_leads.config import settings
from batmitzvah_leads.models.lead import Lead


class Base(DeclarativeBase):
    pass


class LeadORM(Base):
    __tablename__ = "leads"
    __table_args__ = (
        UniqueConstraint("content_hash", name="uq_content_hash"),
    )

    id = Column(String(36), primary_key=True)
    name = Column(String(255), index=True)
    name_normalized = Column(String(255))
    phone = Column(String(30))
    phone_normalized = Column(String(20), index=True)
    phone_hash = Column(String(64), index=True)
    email = Column(String(255))
    facebook_url = Column(String(512))
    instagram_handle = Column(String(100))
    event_location = Column(String(100), index=True)
    event_date = Column(String(100))
    source_url = Column(String(2048))
    source_platform = Column(String(50), index=True)
    raw_snippet = Column(Text)
    score = Column(Float, index=True, default=0.0)
    confidence = Column(Float, default=0.0)
    discovered_at = Column(DateTime, default=datetime.utcnow, index=True)
    run_id = Column(String(36), index=True)
    content_hash = Column(String(64), unique=True, index=True)
    embedding_id = Column(String(100))
    is_duplicate = Column(Boolean, default=False, index=True)
    contact_status = Column(String(50), default="new", index=True)  # new|contacted|converted|irrelevant


class LeadStore:
    def __init__(self, db_path: Optional[str] = None):
        path = db_path or settings.leads_db_path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._engine = create_engine(
            f"sqlite:///{path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(self._engine)
        self._Session = sessionmaker(bind=self._engine, expire_on_commit=False)

    # ------------------------------------------------------------------ #
    # Dedup checks
    # ------------------------------------------------------------------ #

    def phone_hash_exists(self, phone_hash: str) -> bool:
        """Stage 1: phone anchor dedup."""
        with self._Session() as s:
            row = s.scalar(
                select(LeadORM.id).where(
                    LeadORM.phone_hash == phone_hash,
                    LeadORM.is_duplicate.is_(False),
                ).limit(1)
            )
            return row is not None

    def content_hash_exists(self, content_hash: str) -> bool:
        """Stage 2: exact hash dedup."""
        with self._Session() as s:
            row = s.scalar(
                select(LeadORM.id).where(LeadORM.content_hash == content_hash).limit(1)
            )
            return row is not None

    # ------------------------------------------------------------------ #
    # Write
    # ------------------------------------------------------------------ #

    def upsert(self, lead: Lead) -> bool:
        """Insert lead. Returns True if inserted, False if duplicate."""
        # Stage 1 — phone anchor
        if lead.phone_hash and self.phone_hash_exists(lead.phone_hash):
            return False
        # Stage 2 — content hash
        if lead.content_hash and self.content_hash_exists(lead.content_hash):
            return False

        orm = LeadORM(
            id=lead.id,
            name=lead.name,
            name_normalized=lead.name_normalized,
            phone=lead.phone,
            phone_normalized=lead.phone_normalized,
            phone_hash=lead.phone_hash,
            email=lead.email,
            facebook_url=lead.facebook_url,
            instagram_handle=lead.instagram_handle,
            event_location=lead.event_location,
            event_date=lead.event_date,
            source_url=lead.source_url,
            source_platform=lead.source_platform,
            raw_snippet=lead.raw_snippet[:500] if lead.raw_snippet else "",
            score=lead.score,
            confidence=lead.confidence,
            discovered_at=lead.discovered_at,
            run_id=lead.run_id,
            content_hash=lead.content_hash,
            embedding_id=lead.embedding_id,
            is_duplicate=lead.is_duplicate,
        )
        with self._Session() as s:
            s.merge(orm)
            s.commit()
        return True

    def upsert_batch(self, leads: list[Lead]) -> int:
        """Insert a batch; returns count of new (non-duplicate) leads saved."""
        return sum(self.upsert(lead) for lead in leads)

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #

    def count(self, run_id: Optional[str] = None) -> int:
        with self._Session() as s:
            q = select(func.count(LeadORM.id)).where(LeadORM.is_duplicate.is_(False))
            if run_id:
                q = q.where(LeadORM.run_id == run_id)
            return s.scalar(q) or 0

    def get_by_run(self, run_id: str) -> list[Lead]:
        with self._Session() as s:
            rows = s.scalars(
                select(LeadORM)
                .where(LeadORM.run_id == run_id, LeadORM.is_duplicate.is_(False))
                .order_by(LeadORM.score.desc())
            ).all()
            return [_orm_to_lead(r) for r in rows]

    def get_all(self, min_score: float = 0.0) -> list[Lead]:
        with self._Session() as s:
            rows = s.scalars(
                select(LeadORM)
                .where(LeadORM.is_duplicate.is_(False), LeadORM.score >= min_score)
                .order_by(LeadORM.score.desc())
            ).all()
            return [_orm_to_lead(r) for r in rows]

    # ------------------------------------------------------------------ #
    # Maintenance
    # ------------------------------------------------------------------ #

    def delete_old_leads(self, retention_days: Optional[int] = None) -> int:
        """Delete leads older than retention_days. Returns count deleted."""
        days = retention_days or settings.lead_retention_days
        cutoff = datetime.utcnow() - timedelta(days=days)
        with self._Session() as s:
            rows = s.scalars(
                select(LeadORM).where(LeadORM.discovered_at < cutoff)
            ).all()
            count = len(rows)
            for r in rows:
                s.delete(r)
            s.commit()
        return count


def _orm_to_lead(row: LeadORM) -> Lead:
    return Lead(
        id=row.id,
        name=row.name,
        name_normalized=row.name_normalized,
        phone=row.phone,
        phone_normalized=row.phone_normalized,
        phone_hash=row.phone_hash,
        email=row.email,
        facebook_url=row.facebook_url,
        instagram_handle=row.instagram_handle,
        event_location=row.event_location,
        event_date=row.event_date,
        source_url=row.source_url,
        source_platform=row.source_platform,
        raw_snippet=row.raw_snippet or "",
        score=row.score or 0.0,
        confidence=row.confidence or 0.0,
        discovered_at=row.discovered_at,
        run_id=row.run_id or "",
        content_hash=row.content_hash or "",
        embedding_id=row.embedding_id,
        is_duplicate=row.is_duplicate or False,
    )
