# Image commune pour l'API, les migrations et les workers.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv/docuflow/backend
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-fra tesseract-ocr-ara && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt && groupadd -g 10001 docuflow && useradd -u 10001 -g docuflow -m docuflow && mkdir -p /srv/docuflow/data && chown docuflow:docuflow /srv/docuflow/data
COPY --chown=docuflow:docuflow . .
USER docuflow
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
