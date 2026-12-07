# Multi-stage Dockerfile for FoundrPing (Hugging Face Spaces compatible, non-root UID 1000 on port 7860)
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
    PORT=7860 \
    HOME=/home/user \
    HF_HOME=/home/user/.cache/huggingface

# Create non-root UID 1000 user required by Hugging Face Spaces
RUN groupadd -g 1000 user && useradd -m -u 1000 -g 1000 user

ARG INSTALL_MINILM=true

COPY requirements.txt requirements-ml.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    if [ "$INSTALL_MINILM" = "true" ]; then \
        pip install --no-cache-dir -r requirements-ml.txt && \
        python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"; \
    fi

COPY backend/ ./backend/
COPY data_pipeline/ ./data_pipeline/
COPY email_finder/ ./email_finder/
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

RUN mkdir -p /app/data /home/user/.cache/huggingface && \
    python -m data_pipeline.load_db && \
    chown -R 1000:1000 /app /home/user && \
    chmod -R a+rwX /app/data

USER 1000:1000
EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"7860\")}/api/health', timeout=3)"

CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
