FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 INSUREINSIGHT_RUNTIME=/data
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-client libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt
COPY insureinsight insureinsight
COPY scripts scripts
COPY sql sql
COPY prior/part3 prior/part3
COPY web web
RUN useradd --uid 10001 --create-home appuser && mkdir /data && chown appuser:appuser /data
USER appuser
EXPOSE 8000
CMD ["python", "scripts/start_backend.py"]
