"""SQLAlchemy models + CRUD for run history and per-run log lines."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from sqlalchemy import (
    Column, DateTime, Integer, String, Text, Boolean,
    create_engine, select, func,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from batmitzvah_leads.config import settings


class _Base(DeclarativeBase):
    pass


class RunORM(_Base):
    __tablename__ = "runs"

    run_id      = Column(String(36), primary_key=True)
    status      = Column(String(20), default="running", index=True)   # running|done|error
    location    = Column(String(100), default="")
    target      = Column(Integer, default=0)
    max_iter    = Column(Integer, default=3)
    persisted   = Column(Integer, default=0)
    error       = Column(Text, default=None)
    started_at  = Column(DateTime, default=datetime.utcnow, index=True)
    finished_at = Column(DateTime, default=None)


class RunLogORM(_Base):
    __tablename__ = "run_logs"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    run_id     = Column(String(36), index=True)
    level      = Column(String(10), default="INFO")
    message    = Column(Text)
    is_summary = Column(Boolean, default=False)
    summary    = Column(Text, default=None)   # JSON string when is_summary=True
    ts         = Column(DateTime, default=datetime.utcnow)


class RunStore:
    def __init__(self, db_path: Optional[str] = None):
        path = db_path or settings.leads_db_path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._engine = create_engine(
            f"sqlite:///{path}",
            connect_args={"check_same_thread": False},
        )
        _Base.metadata.create_all(self._engine)
        self._Session = sessionmaker(bind=self._engine, expire_on_commit=False)

    # ── Runs ──────────────────────────────────────────────────────────────

    def create_run(self, run_id: str, location: str, target: int, max_iter: int) -> None:
        with self._Session() as s:
            s.merge(RunORM(run_id=run_id, location=location, target=target, max_iter=max_iter))
            s.commit()

    def finish_run(self, run_id: str, status: str, persisted: int, error: Optional[str]) -> None:
        with self._Session() as s:
            row = s.get(RunORM, run_id)
            if row:
                row.status = status
                row.persisted = persisted
                row.error = error
                row.finished_at = datetime.utcnow()
                s.commit()

    def list_runs(self, limit: int = 50) -> list[dict]:
        with self._Session() as s:
            rows = s.scalars(
                select(RunORM).order_by(RunORM.started_at.desc()).limit(limit)
            ).all()
            return [self._run_to_dict(r) for r in rows]

    # ── Logs ──────────────────────────────────────────────────────────────

    def append_log(self, run_id: str, level: str, message: str,
                   is_summary: bool = False, summary: Optional[dict] = None) -> None:
        with self._Session() as s:
            s.add(RunLogORM(
                run_id=run_id,
                level=level,
                message=message,
                is_summary=is_summary,
                summary=json.dumps(summary, ensure_ascii=False) if summary else None,
            ))
            s.commit()

    def get_logs(self, run_id: str, limit: int = 2000) -> list[dict]:
        with self._Session() as s:
            rows = s.scalars(
                select(RunLogORM)
                .where(RunLogORM.run_id == run_id)
                .order_by(RunLogORM.id)
                .limit(limit)
            ).all()
            return [self._log_to_dict(r) for r in rows]

    def get_summary_events(self, run_id: str) -> list[dict]:
        with self._Session() as s:
            rows = s.scalars(
                select(RunLogORM)
                .where(RunLogORM.run_id == run_id, RunLogORM.is_summary.is_(True))
                .order_by(RunLogORM.id)
            ).all()
            result = []
            for r in rows:
                try:
                    result.append(json.loads(r.summary))
                except Exception:
                    pass
            return result

    # ── Helpers ───────────────────────────────────────────────────────────

    @staticmethod
    def _run_to_dict(r: RunORM) -> dict:
        return {
            "run_id": r.run_id,
            "status": r.status,
            "location": r.location,
            "target": r.target,
            "max_iter": r.max_iter,
            "persisted": r.persisted,
            "error": r.error,
            "started_at": r.started_at.isoformat() if r.started_at else None,
            "finished_at": r.finished_at.isoformat() if r.finished_at else None,
        }

    @staticmethod
    def _log_to_dict(r: RunLogORM) -> dict:
        return {
            "id": r.id,
            "run_id": r.run_id,
            "level": r.level,
            "message": r.message,
            "is_summary": r.is_summary,
            "summary": json.loads(r.summary) if r.summary else None,
            "ts": r.ts.isoformat() if r.ts else None,
        }
