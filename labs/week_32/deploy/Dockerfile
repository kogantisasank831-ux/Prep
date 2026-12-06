# Build from the repository root:
#   docker build -f labs/week_32/deploy/Dockerfile -t prep-week32-api:local .
FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only what the service imports; no tests, notebooks or secrets.
COPY labs/week_32 labs/week_32

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8032
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8032/health', timeout=2)"
CMD ["uvicorn", "labs.week_32.service:app", "--host", "0.0.0.0", "--port", "8032"]
