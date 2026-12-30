import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

DB = Path(os.environ.get("ACME_DB", "jobs.sqlite"))


def initialize():
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                request_key TEXT PRIMARY KEY,
                job_id TEXT NOT NULL UNIQUE,
                document TEXT NOT NULL
            )
        """)


def submit(request_key, document):
    proposed = uuid4().hex
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("""
            INSERT INTO jobs VALUES (?, ?, ?) ON CONFLICT(request_key) DO NOTHING
        """, (request_key, proposed, document))
        job_id, original = db.execute(
            "SELECT job_id, document FROM jobs WHERE request_key = ?", (request_key,)
        ).fetchone()
        if original != document:
            return "409 Conflict", {"error": "request key already names another document"}
    print(json.dumps({"event": "job_accepted", "job_id": job_id, "replay": job_id != proposed}))
    return "202 Accepted", {"job_id": job_id, "document": document}


def application(environ, start_response):
    path = environ["PATH_INFO"]
    method = environ["REQUEST_METHOD"]
    content_type = "application/json"
    if method == "GET" and path == "/live":
        status, payload = "200 OK", {"status": "live"}
    elif method == "GET" and path in ("/ready", "/metrics"):
        with closing(sqlite3.connect(DB)) as db:
            count = db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        status = "200 OK"
        if path == "/metrics":
            content_type = "text/plain; version=0.0.4"
            payload = f"# TYPE acme_freight_jobs gauge\nacme_freight_jobs {count}\n"
        else:
            payload = {"status": "ready"}
    elif method == "POST" and path.startswith("/jobs/") and path[6:]:
        key = environ.get("HTTP_IDEMPOTENCY_KEY", "")
        if 0 < len(key) <= 128:
            status, payload = submit(key, path[6:])
        else:
            status, payload = "400 Bad Request", {"error": "provide an idempotency key"}
    else:
        status, payload = "404 Not Found", {"error": "route not found"}
    body = (payload if isinstance(payload, str) else json.dumps(payload)).encode()
    start_response(status, [("Content-Type", content_type), ("Content-Length", str(len(body)))])
    return [body]


initialize()
