FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/opt/medicore-common

WORKDIR /app

RUN useradd --create-home --uid 10001 appuser

COPY medical-records-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common /opt/medicore-common
COPY medical-records-service/alembic.ini ./alembic.ini
COPY medical-records-service/migrations ./migrations
COPY medical-records-service/app ./app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
