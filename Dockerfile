# Multi-stage Dockerfile for FoundrPing (Hugging Face Spaces compatible on port 7860)
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860

ARG INSTALL_MINILM=false

COPY requirements.txt requirements-ml.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    if [ "$INSTALL_MINILM" = "true" ]; then pip install --no-cache-dir -r requirements-ml.txt; fi

COPY backend/ ./backend/
COPY data_pipeline/ ./data_pipeline/
COPY email_finder/ ./email_finder/
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

RUN mkdir -p /app/data && python -m data_pipeline.load_db

EXPOSE 7860

CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
