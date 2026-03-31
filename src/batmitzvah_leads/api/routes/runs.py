"""POST /api/runs  — start agent, stream logs via SSE."""

import asyncio
import logging
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from batmitzvah_leads.config import settings

router = APIRouter()

# In-memory run registry {run_id: {"status", "logs", "persisted_count", "done"}}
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
        "persisted_count": 0,
        "done": False,
        "error": None,
    }

    # Launch agent in background
    asyncio.create_task(_run_agent(run_id, req))
    return {"run_id": run_id}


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


@router.get("/runs/{run_id}")
async def get_run(run_id: str):
    return _runs.get(run_id, {"error": "not found"})


# ── Internals ──────────────────────────────────────────────────────────────

async def _event_generator(run_id: str) -> AsyncGenerator[str, None]:
    sent = 0
    run = _runs[run_id]
    while True:
        logs = run["logs"]
        while sent < len(logs):
            line = logs[sent].replace("\n", " ")
            yield f"data: {line}\n\n"
            sent += 1
        if run["done"]:
            yield f"data: __DONE__ persisted={run['persisted_count']}\n\n"
            break
        await asyncio.sleep(0.3)


async def _run_agent(run_id: str, req: RunRequest) -> None:
    run = _runs[run_id]

    class _SSEHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            run["logs"].append(f"[{record.levelname}] {record.getMessage()}")

    handler = _SSEHandler()
    logger = logging.getLogger("batmitzvah_leads")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)

    try:
        settings.ensure_data_dirs()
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
    except Exception as exc:
        run["status"] = "error"
        run["error"] = str(exc)
        run["logs"].append(f"❌ שגיאה: {exc}")
    finally:
        logger.removeHandler(handler)
        run["done"] = True
