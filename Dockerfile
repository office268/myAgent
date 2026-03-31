# Stage 1: build React frontend
FROM node:20-slim AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ .
RUN npm run build

# Stage 2: Python + Playwright runtime
FROM python:3.11-slim
WORKDIR /app

# System dependencies required by Playwright's Chromium
RUN apt-get update && apt-get install -y --no-install-recommends \
    libnss3 libnspr4 libdbus-1-3 \
    libatk1.0-0 libatk-bridge2.0-0 \
    libcups2 libxcomposite1 libxdamage1 libxrandr2 \
    libgbm1 libxkbcommon0 libasound2 \
    libpango-1.0-0 libcairo2 libglib2.0-0 \
    fonts-liberation ca-certificates wget \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
COPY src/ src/
RUN pip install --no-cache-dir .

ENV PYTHONPATH=/app/src

# Install Playwright's Chromium browser + its OS deps
RUN playwright install chromium --with-deps

# NOTE: The sentence-transformers model is downloaded at first startup (not build time).
# Set HF_HOME to a Railway Volume path (e.g. /data/hf_cache) so the model persists
# across deployments and is never re-downloaded unless you click "Refresh Model" in the UI.

# Copy project files
COPY . .

# Copy React build from stage 1
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

EXPOSE 8000

# PORT is set by Railway; fall back to 8000 for local Docker runs
CMD uvicorn batmitzvah_leads.api.main:app --host 0.0.0.0 --port ${PORT:-8000}
