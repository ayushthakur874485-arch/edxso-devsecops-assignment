FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY worker.py .

RUN useradd -m workeruser && chown -R workeruser:workeruser /app
USER workeruser

CMD ["sh", "-c", "rq worker video_jobs --url ${REDIS_URL}"]
