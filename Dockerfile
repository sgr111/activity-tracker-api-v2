# ---------- Stage 1: builder ----------
# git is needed only to install llm-observability (git+https in requirements.txt).
# Every other dependency installs from prebuilt wheels, so no compiler is needed.
FROM python:3.11-slim-bookworm AS builder
WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ---------- Stage 2: runtime ----------
# Same base as the builder, so the installed packages match the Python version.
FROM python:3.11-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

# Installed packages only (no git, no pip cache)
COPY --from=builder /install /usr/local

# Run as a non-root user; /app is owned by it so the app can write files if it needs to.
# /data holds the trained anomaly model. It is created here, owned by appuser, so that a
# named volume mounted on it is writable by the non-root user.
RUN useradd --create-home --uid 10001 appuser \
    && chown appuser:appuser /app \
    && mkdir /data \
    && chown appuser:appuser /data
ENV ANOMALY_MODEL_PATH=/data/anomaly_model.pkl
COPY --chown=appuser:appuser . .
USER appuser

EXPOSE 8000

# python:slim has no curl, so use Python itself for the check
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
