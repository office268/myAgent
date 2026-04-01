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
    llm_provider: str = "anthropic"   # "anthropic" | "openai" | "google"
    llm_model: str = "claude-sonnet-4-6"
    llm_api_key: str = ""             # empty = use Railway env var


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


@router.post("/admin/model/refresh")
async def refresh_model():
    """Force re-download of the HuggingFace embedding model to the persistent volume."""
    loop = asyncio.get_event_loop()
    try:
        from batmitzvah_leads.memory.vector_store import ensure_model_downloaded
        downloaded = await loop.run_in_executor(None, lambda: ensure_model_downloaded(force=True))
        return {"status": "refreshed" if downloaded else "already_current"}
    except Exception as exc:
        return {"status": "error", "detail": str(exc)}


@router.post("/admin/setup-volume")
async def setup_volume():
    """
    Create a Railway persistent volume (mount /data) and set HF_HOME + DATA_DIR env vars.
    Requires RAILWAY_API_TOKEN env var (set manually in Railway → Variables).
    RAILWAY_PROJECT_ID / SERVICE_ID / ENVIRONMENT_ID are auto-injected by Railway.
    """
    import json
    import os
    import urllib.error
    import urllib.request

    API_URL = "https://backboard.railway.com/graphql/v2"

    try:
        token = os.environ.get("RAILWAY_API_TOKEN", "")
        project_id = os.environ.get("RAILWAY_PROJECT_ID", "")
        service_id = os.environ.get("RAILWAY_SERVICE_ID", "")
        environment_id = os.environ.get("RAILWAY_ENVIRONMENT_ID", "")

        missing = [k for k, v in [
            ("RAILWAY_API_TOKEN", token),
            ("RAILWAY_PROJECT_ID", project_id),
            ("RAILWAY_SERVICE_ID", service_id),
            ("RAILWAY_ENVIRONMENT_ID", environment_id),
        ] if not v]
        if missing:
            return {"status": "error", "detail": f"Missing env vars: {', '.join(missing)}"}

        def _gql(query: str, variables: dict) -> dict:
            payload = json.dumps({"query": query, "variables": variables}).encode()
            req = urllib.request.Request(
                API_URL,
                data=payload,
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read())
            except urllib.error.HTTPError as exc:
                raise RuntimeError(f"Railway API HTTP {exc.code}: {exc.read().decode(errors='replace')}") from exc
            except Exception as exc:
                raise RuntimeError(f"Railway API request failed: {exc}") from exc
            if "errors" in data:
                msgs = [e.get("message", str(e)) for e in data["errors"]]
                raise RuntimeError("; ".join(msgs))
            return data.get("data", {})

        steps = []

        # Step 1: Create volume
        try:
            result = _gql("""
                mutation VolumeCreate($input: VolumeCreateInput!) {
                  volumeCreate(input: $input) { id }
                }
            """, {"input": {
                "projectId": project_id,
                "serviceId": service_id,
                "mountPath": "/data",
                "environmentId": environment_id,
            }})
            steps.append({"step": "volume", "status": "created", "id": result.get("volumeCreate", {}).get("id", "")})
        except Exception as exc:
            msg = str(exc).lower()
            if "already" in msg or "exist" in msg or "duplicate" in msg:
                steps.append({"step": "volume", "status": "already_exists"})
            else:
                return {"status": "error", "detail": str(exc), "steps": steps}

        # Step 2: Set both env vars in a single call
        try:
            _gql("""
                mutation VariableCollectionUpsert($input: VariableCollectionUpsertInput!) {
                  variableCollectionUpsert(input: $input)
                }
            """, {"input": {
                "projectId": project_id,
                "serviceId": service_id,
                "environmentId": environment_id,
                "variables": {"HF_HOME": "/data/hf_cache", "DATA_DIR": "/data/app"},
            }})
            steps.append({"step": "var_HF_HOME", "status": "set", "value": "/data/hf_cache"})
            steps.append({"step": "var_DATA_DIR", "status": "set", "value": "/data/app"})
        except Exception as exc:
            steps.append({"step": "var_HF_HOME", "status": "error", "detail": str(exc)})
            steps.append({"step": "var_DATA_DIR", "status": "error", "detail": str(exc)})

        return {"status": "done", "steps": steps}

    except Exception as exc:
        return {"status": "error", "detail": f"Unexpected error: {exc}"}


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
        from batmitzvah_leads.tools.llm_factory import get_env_key
        effective_llm_key = req.llm_api_key or get_env_key(req.llm_provider)
        if not effective_llm_key:
            provider_env = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "google": "GOOGLE_API_KEY"}
            env_var = provider_env.get(req.llm_provider, f"{req.llm_provider.upper()}_API_KEY")
            raise ValueError(f"API key עבור {req.llm_provider} חסר — הזן ב-UI או הגדר {env_var} ב-Railway → Variables")
        if not settings.tavily_api_key:
            raise ValueError("TAVILY_API_KEY חסר — הגדר ב-Railway → Variables")

        from batmitzvah_leads.pipeline.runner import LeadFinderPipeline

        run["logs"].append(
            f"הפעלת ריצה — יעד: {req.target_leads} לידים | עיר: {req.location or 'כל ישראל'} | "
            f"LLM: {req.llm_provider}/{req.llm_model}"
        )

        pipeline = LeadFinderPipeline(
            target_leads=req.target_leads,
            location_filter=req.location,
            max_iterations=req.max_iterations,
            llm_provider=req.llm_provider,
            llm_model=req.llm_model,
            llm_api_key=req.llm_api_key,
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
