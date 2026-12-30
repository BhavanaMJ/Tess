FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 TESS_ALLOW_DEV_TOKENS=0
WORKDIR /srv/tess
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install -r requirements.txt
RUN groupadd --gid 10001 tess && useradd --uid 10001 --gid 10001 --no-create-home tess
COPY --chown=tess:tess app ./app
COPY --chown=tess:tess migrations ./migrations
COPY --chown=tess:tess scripts/tess_backup.py ./scripts/tess_backup.py
RUN mkdir -p data app/data app/media logs && chown -R tess:tess /srv/tess
USER tess
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=45s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
