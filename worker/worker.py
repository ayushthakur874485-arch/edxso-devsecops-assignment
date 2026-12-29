import logging
import os
import random
import time

import psycopg2
from pythonjsonlogger import jsonlogger

logger = logging.getLogger("edxso-worker")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(jsonlogger.JsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s %(request_id)s %(job_id)s"))
logger.addHandler(handler)

DATABASE_URL = os.environ["DATABASE_URL"]
SIM_MIN = int(os.environ.get("SIM_MIN_SECONDS", "30"))
SIM_MAX = int(os.environ.get("SIM_MAX_SECONDS", "90"))

def process_video_job(job_id: str, user_id: str, request_id: str):
    logger.info("Worker picked up job", extra={"request_id": request_id, "job_id": job_id})
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False

    try:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL app.current_user_role = 'admin'")
            cur.execute(
                "UPDATE jobs SET status = 'PROCESSING', attempts = attempts + 1, updated_at = NOW() "
                "WHERE id = %s RETURNING credit_cost",
                (job_id,),
            )
            row = cur.fetchone()
            if not row:
                return
        conn.commit()

        duration = random.randint(SIM_MIN, SIM_MAX)
        time.sleep(duration)

        if random.random() < 0.10:
            raise RuntimeError("Simulated GPU rendering timeout")

        with conn.cursor() as cur:
            cur.execute("SET LOCAL app.current_user_role = 'admin'")
            cur.execute(
                "UPDATE jobs SET status = 'SUCCEEDED', result_url = %s, updated_at = NOW() WHERE id = %s",
                (f"https://cdn.example.internal/videos/{job_id}.mp4", job_id),
            )
            cur.execute(
                "INSERT INTO credit_ledger (user_id, job_id, entry_type, amount) "
                "VALUES (%s, %s, 'COMMIT', 0) ON CONFLICT DO NOTHING",
                (user_id, job_id),
            )
        conn.commit()
        logger.info("Job succeeded", extra={"request_id": request_id, "job_id": job_id})

    except Exception as exc:
        conn.rollback()
        logger.error("Job failed; issuing refund", extra={"request_id": request_id, "job_id": job_id, "error": str(exc)})
        with conn.cursor() as cur:
            cur.execute("SET LOCAL app.current_user_role = 'admin'")
            cur.execute(
                "UPDATE jobs SET status = 'FAILED', error_message = %s, updated_at = NOW() WHERE id = %s RETURNING credit_cost",
                (str(exc), job_id),
            )
            row = cur.fetchone()
            if row:
                cost = row[0]
                cur.execute(
                    "INSERT INTO credit_ledger (user_id, job_id, entry_type, amount) "
                    "VALUES (%s, %s, 'REFUND', %s) ON CONFLICT DO NOTHING",
                    (user_id, job_id, cost),
                )
                if cur.rowcount > 0:
                    cur.execute("UPDATE users SET credit_balance = credit_balance + %s WHERE id = %s", (cost, user_id))
        conn.commit()
    finally:
        conn.close()
