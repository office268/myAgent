"""FastAPI application — serves REST API + built React frontend."""

import asyncio
import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from batmitzvah_leads.api.routes import leads, runs, export

app = FastAPI(title="Bat Mitzvah Leads API", version="1.0.0")


@app.get("/health", include_in_schema=False)
async def health():
    return {"status": "ok"}

# CORS — allow React dev server in development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routers
app.include_router(leads.router, prefix="/api")
app.include_router(runs.router,  prefix="/api")
app.include_router(export.router, prefix="/api")

# Serve built React frontend (production)
_DIST = Path(__file__).parent.parent.parent.parent / "frontend" / "dist"
if _DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        """Serve index.html for all non-API routes (SPA fallback)."""
        return FileResponse(str(_DIST / "index.html"))
