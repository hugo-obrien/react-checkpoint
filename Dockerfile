# Multi-stage build: frontend (Vite) -> backend (FastAPI serves the SPA).

# ---- Stage 1: build React app ----
FROM node:22-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: FastAPI backend + built SPA ----
FROM python:3.12-slim AS runtime
WORKDIR /app/backend

# Install Python deps first (cache layer)
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source
COPY backend/ ./

# Copy compiled frontend; FastAPI serves it via SPA fallback
COPY --from=frontend-build /app/frontend/dist /app/static
ENV SPA_DIST_DIR=/app/static

EXPOSE 8000

# Schema is created via Alembic (never create_all at runtime); then seed admin, then run app.
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
