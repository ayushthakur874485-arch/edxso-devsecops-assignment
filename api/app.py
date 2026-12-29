import logging
import os
import time
import uuid
from contextlib import contextmanager

from psycopg2.pool import ThreadedConnectionPool
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST
from pythonjsonlogger import jsonlogger
from redis import Redis
from rq import Queue
from flask import Flask, jsonify, request, g

logger = logging.getLogger("edxso-api")
logger.setLevel(logging.INFO)
log_handler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s %(request_id)s %(job_id)s")
log_handler.setFormatter(formatter)
logger.addHandler(log_handler)

app = Flask(__name__)

DATABASE_URL = os.environ["DATABASE_URL"]
REDIS_URL = os.environ["REDIS_URL"]
JOB_CREDIT_COST = int(os.environ.get("JOB_CREDIT_COST", "10"))

db_pool = ThreadedConnectionPool(minconn=2, maxconn=20, dsn=DATABASE_URL)
redis_conn = Redis.from_url(REDIS_URL)
job_queue = Queue("video_jobs", connection=redis_conn)

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency", ["endpoint"])
QUEUE_LENGTH = Gauge("video_job_queue_length", "Current Redis queue length")
JOBS_CREATED = Counter("video_jobs_created_total", "Total video jobs created")
JOBS_ERRORS = Counter("video_jobs_api_errors_total", "API errors during job creation")

@contextmanager
def get_db_conn(user_id=None, user_role="user"):
    conn = db_pool.getconn()
    try:
        with conn.cursor() as cur:
            if user_id:
                cur.execute("SET LOCAL app.current_user_id = %s", (str(user_id),))
            cur.execute("SET LOCAL app.current_user_role = %s", (user_role,))
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        db_pool.putconn(conn)

@app.before_request
def before_request():
    g.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    g.start_time = time.time()

@app.after_request
def after_request(response):
    latency = time.time() - getattr(g, "start_time", time.time())
    endpoint = request.endpoint or "unknown"
    REQUEST_COUNT.labels(request.method, endpoint, response.status_code).inc()
    REQUEST_LATENCY.labels(endpoint).observe(latency)
    response.headers["X-Request-ID"] = getattr(g, "request_id", "")
    return response

@app.route("/health", methods=["GET"])
def health():
    try:
        redis_conn.ping()
        with get_db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return jsonify({"status": "ok"}), 200
    except Exception as e:
        logger.error("Healthcheck failed", extra={"request_id": g.request_id, "job_id": None, "error": str(e)})
        return jsonify({"status": "unhealthy"}), 503

@app.route("/metrics", methods=["GET"])
def metrics():
    QUEUE_LENGTH.set(len(job_queue))
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

@app.route("/api/generate", methods=["POST"])
def generate_video():
    data = request.get_json(silent=True) or {}
    user_id = request.headers.get("X-User-ID")
    idempotency_key = request.headers.get("Idempotency-Key") or data.get("idempotency_key")
    prompt = (data.get("prompt") or "").strip()

    if not user_id or not idempotency_key or not prompt:
        JOBS_ERRORS.inc()
        return jsonify({"error": "X-User-ID header, idempotency_key, and prompt are required"}), 400

    try:
        with get_db_conn(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, status FROM jobs WHERE idempotency_key = %s", (idempotency_key,))
                existing = cur.fetchone()
                if existing:
                    return jsonify({"job_id": existing[0], "status": existing[1], "deduplicated": True}), 200

                cur.execute(
                    "UPDATE users SET credit_balance = credit_balance - %s "
                    "WHERE id = %s AND credit_balance >= %s RETURNING credit_balance",
                    (JOB_CREDIT_COST, user_id, JOB_CREDIT_COST),
                )
                row = cur.fetchone()
                if not row:
                    JOBS_ERRORS.inc()
                    return jsonify({"error": "Insufficient credits or invalid user"}), 402

                cur.execute(
                    "INSERT INTO jobs (user_id, idempotency_key, prompt, status, credit_cost) "
                    "VALUES (%s, %s, %s, 'QUEUED', %s) RETURNING id",
                    (user_id, idempotency_key, prompt, JOB_CREDIT_COST),
                )
                job_id = str(cur.fetchone()[0])

                cur.execute(
                    "INSERT INTO credit_ledger (user_id, job_id, entry_type, amount) "
                    "VALUES (%s, %s, 'RESERVE', %s)",
                    (user_id, job_id, -JOB_CREDIT_COST),
                )

        job_queue.enqueue("worker.process_video_job", job_id, user_id, g.request_id, job_id=job_id)
        JOBS_CREATED.inc()
        QUEUE_LENGTH.set(len(job_queue))

        logger.info("Job queued", extra={"request_id": g.request_id, "job_id": job_id})
        return jsonify({"job_id": job_id, "status": "QUEUED"}), 202

    except Exception as e:
        JOBS_ERRORS.inc()
        logger.error("Failed to create job", extra={"request_id": g.request_id, "job_id": None, "error": str(e)})
        return jsonify({"error": "Internal server error"}), 500

@app.route("/api/jobs/<job_id>", methods=["GET"])
def get_job(job_id):
    user_id = request.headers.get("X-User-ID")
    if not user_id:
        return jsonify({"error": "Unauthorized: X-User-ID required"}), 401

    try:
        with get_db_conn(user_id=user_id) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, status, prompt, credit_cost, attempts, result_url, error_message, created_at, updated_at "
                    "FROM jobs WHERE id = %s AND user_id = %s",
                    (job_id, user_id),
                )
                row = cur.fetchone()
                if not row:
                    return jsonify({"error": "Job not found"}), 404

                return jsonify({
                    "job_id": row[0],
                    "status": row[1],
                    "prompt": row[2],
                    "credit_cost": row[3],
                    "attempts": row[4],
                    "result_url": row[5],
                    "error_message": row[6],
                    "created_at": row[7].isoformat(),
                    "updated_at": row[8].isoformat(),
                }), 200
    except Exception as e:
        logger.error("Failed to fetch job", extra={"request_id": g.request_id, "job_id": job_id, "error": str(e)})
        return jsonify({"error": "Invalid job ID or server error"}), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
