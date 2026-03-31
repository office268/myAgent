"""POST /api/runs  — start agent, stream logs via SSE."""

import asyncio
import json
import logging
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from batmitzvah_leads.config import settings
from batmitzvah_leads.memory.run_store import RunStore

router = APIRouter()

# In-memory run registry {run_id: {"status", "logs", "persisted_count", "done", "task"}}
_runs: dict[str, dict] = {}


class RunRequest(BaseModel):
    target_leads: int = 50
    location: str = ""
    max_iterations: int = 3


@router.post("/runs")
async def start_run(req: RunRequest):
    run_id = str(uuid.uuid4())
    _runs[run_id] = {
        "status": "running",
        "logs": [],
        "summary_events": [],
        "persisted_count": 0,
        "done": False,
        "error": None,
    }

    # Persist run record to DB immediately
    try:
        settings.ensure_data_dirs()
        RunStore().create_run(run_id, req.location, req.target_leads, req.max_iterations)
    except Exception:
        pass  # don't block start on DB write failure

    # Launch agent in background — store task ref for cancellation
    task = asyncio.create_task(_run_agent(run_id, req))
    _runs[run_id]["task"] = task
    return {"run_id": run_id}


@router.post("/runs/{run_id}/cancel")
async def cancel_run(run_id: str):
    """Cancel a running agent task."""
    run = _runs.get(run_id)
    if not run:
        return {"cancelled": False, "reason": "not found"}
    if run.get("done"):
        return {"cancelled": False, "reason": "already done"}
    task: asyncio.Task | None = run.get("task")
    if task and not task.done():
        task.cancel()
    run["status"] = "cancelled"
    run["error"] = "בוטל על ידי המשתמש"
    run["logs"].append("⛔ הריצה בוטלה על ידי המשתמש")
    run["done"] = True
    try:
        RunStore().finish_run(run_id, "cancelled", run.get("persisted_count", 0), "בוטל על ידי המשתמש")
    except Exception:
        pass
    return {"cancelled": True}


@router.get("/runs/{run_id}/stream")
async def stream_logs(run_id: str):
    """SSE endpoint — streams log lines until the run finishes."""
    if run_id not in _runs:
        return StreamingResponse(
            iter(["data: {\"error\": \"run not found\"}\n\n"]),
            media_type="text/event-stream",
        )
    return StreamingResponse(
        _event_generator(run_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/runs")
async def list_runs():
    """Return history of all past runs from DB."""
    try:
        settings.ensure_data_dirs()
        return RunStore().list_runs()
    except Exception:
        return []


@router.get("/runs/{run_id}/logs")
async def get_run_logs(run_id: str):
    """Return persisted logs for a run (survives server restart)."""
    try:
        settings.ensure_data_dirs()
        return RunStore().get_logs(run_id)
    except Exception:
        return []


@router.get("/runs/{run_id}")
async def get_run(run_id: str):
    return _runs.get(run_id, {"error": "not found"})


# ── Internals ──────────────────────────────────────────────────────────────

async def _event_generator(run_id: str) -> AsyncGenerator[str, None]:
    sent = 0
    summary_sent = 0
    run = _runs[run_id]
    while True:
        # Raw logs
        logs = run["logs"]
        while sent < len(logs):
            line = logs[sent].replace("\n", " ")
            payload = json.dumps({"log": line}, ensure_ascii=False)
            yield f"data: {payload}\n\n"
            sent += 1
        # Business summary events
        summary_events = run["summary_events"]
        while summary_sent < len(summary_events):
            payload = json.dumps({"summary": summary_events[summary_sent]}, ensure_ascii=False)
            yield f"data: {payload}\n\n"
            summary_sent += 1
        if run["done"]:
            payload = json.dumps({"done": True, "persisted_count": run["persisted_count"]}, ensure_ascii=False)
            yield f"data: {payload}\n\n"
            break
        await asyncio.sleep(0.3)


async def _run_agent(run_id: str, req: RunRequest) -> None:
    run = _runs[run_id]
    try:
        settings.ensure_data_dirs()
        _store = RunStore()
    except Exception:
        _store = None

    class _SSEHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            msg = record.getMessage()
            level = record.levelname
            line = f"[{level}] {msg}"
            run["logs"].append(line)

            # Parse structured summary events emitted by nodes
            is_summary = "__SUMMARY__" in msg
            summary_data = None
            if is_summary:
                try:
                    raw = msg.split("__SUMMARY__", 1)[1].strip()
                    summary_data = json.loads(raw)
                    run["summary_events"].append(summary_data)
                except Exception:
                    is_summary = False

            # Persist to DB (non-blocking best-effort)
            if _store:
                try:
                    _store.append_log(run_id, level, msg,
                                      is_summary=is_summary, summary=summary_data)
                except Exception:
                    pass

    handler = _SSEHandler()
    # Capture all batmitzvah_leads loggers + root logger
    for name in ("batmitzvah_leads", "langchain", "langgraph"):
        lg = logging.getLogger(name)
        lg.setLevel(logging.INFO)
        lg.addHandler(handler)
    # Also capture root for any uncaught warnings
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.WARNING)
    root_logger.addHandler(handler)

    try:
        settings.ensure_data_dirs()

        # Validate required API keys before starting
        missing = []
        if not settings.anthropic_api_key:
            missing.append("ANTHROPIC_API_KEY")
        if not settings.tavily_api_key:
            missing.append("TAVILY_API_KEY")
        if missing:
            raise ValueError(f"משתני סביבה חסרים: {', '.join(missing)} — הגדר אותם ב-Railway → Variables")

        from batmitzvah_leads.pipeline.runner import LeadFinderPipeline

        run["logs"].append(f"הפעלת ריצה — יעד: {req.target_leads} לידים | עיר: {req.location or 'כל ישראל'}")

        pipeline = LeadFinderPipeline(
            target_leads=req.target_leads,
            location_filter=req.location,
            max_iterations=req.max_iterations,
        )
        result = await pipeline.run()
        run["persisted_count"] = result.get("persisted_count", 0)
        run["status"] = "done"
        run["logs"].append(f"✅ הסתיים — נשמרו {run['persisted_count']} לידים חדשים")
        if _store:
            try:
                _store.finish_run(run_id, "done", run["persisted_count"], None)
            except Exception:
                pass
    except Exception as exc:
        run["status"] = "error"
        run["error"] = str(exc)
        run["logs"].append(f"❌ שגיאה: {exc}")
        if _store:
            try:
                _store.finish_run(run_id, "error", 0, str(exc))
            except Exception:
                pass
    finally:
        for name in ("batmitzvah_leads", "langchain", "langgraph"):
            logging.getLogger(name).removeHandler(handler)
        logging.getLogger().removeHandler(handler)
        run["done"] = True
