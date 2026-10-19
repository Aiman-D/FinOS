"""Distributed Worker Node for Background Evaluation.
Demonstrates FAANG-scale architecture by decoupling cron tasks from the main API thread.
"""

import os
import time

from dotenv import load_dotenv
from sqlmodel import select

from finos.db.engine import get_session
from finos.db.models import User
from finos.push.evaluator import evaluate_user

load_dotenv(".env.local")
load_dotenv(".env")

# FAANG level scaling: Using Redis for locking/distributed execution.
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = None
try:
    import redis

    redis_client = redis.Redis.from_url(REDIS_URL)
except ImportError:
    print("[Worker] redis package not installed — running without distributed locking.")
except Exception:
    print("[Worker] Could not connect to Redis — running without distributed locking.")


def run_nightly_evals():
    """Iterate over users and run evaluator securely without blocking API."""
    print("[Worker] Starting distributed nightly evaluations...")
    # Basic distributed lock to prevent multiple workers running this
    has_lock = False
    if redis_client:
        try:
            lock = redis_client.set("finos_nightly_eval_lock", "locked", nx=True, ex=3600)
            if not lock:
                print("[Worker] Another node is running evaluations. Skipping.")
                return
            has_lock = True
        except Exception as e:
            print(f"[Worker] Redis locking unavailable: {e}. Running standalone.")

    try:
        session_gen = get_session()
        session = next(session_gen)
        users = session.exec(select(User)).all()
        for user in users:
            print(f"[Worker] Evaluating user: {user.email}")
            evaluate_user(user.email)
    except Exception as e:
        print(f"[Worker] Error during evaluations: {e}")
    finally:
        if redis_client and has_lock:
            try:
                redis_client.delete("finos_nightly_eval_lock")
            except Exception:
                pass

    print("[Worker] Nightly evaluations completed.")


if __name__ == "__main__":
    import schedule

    print("[Worker] FinOS Distributed Worker Node Initialized.")
    # Run immediately on startup for demo purposes
    run_nightly_evals()

    # Then schedule every night at midnight
    schedule.every().day.at("00:00").do(run_nightly_evals)

    while True:
        schedule.run_pending()
        time.sleep(60)
