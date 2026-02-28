import threading
import time

from flask import Flask


def start_cleanup_worker(app: Flask) -> None:
    registry = app.extensions["jobs"]
    interval = app.config["CLEANUP_INTERVAL_SECONDS"]
    ttl_minutes = app.config["JOB_TTL_MINUTES"]

    def loop() -> None:
        while True:
            with app.app_context():
                registry.cleanup_expired(ttl_minutes)
            time.sleep(interval)

    registry.cleanup_expired(ttl_minutes)
    worker = threading.Thread(target=loop, daemon=True, name="cleanup-worker")
    worker.start()

