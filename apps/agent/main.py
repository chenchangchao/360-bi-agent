"""v0.1 readiness only. No model calls or user SQL."""

import psycopg
from fastapi import FastAPI, Response

from scripts.local import connect

app = FastAPI(title="360 BI Agent", version="0.1.0")


@app.get("/health")
def health():
    return {"ok": True, "service": "agent"}


@app.get("/ready")
def ready(response: Response):
    try:
        with connect("agent") as db:
            role, readonly = db.execute(
                "select current_user,current_setting('transaction_read_only')"
            ).fetchone()
            db.execute("select 1 from ads.overview limit 1")
            if role == "bi_agent" and readonly == "on":
                return {"ok": True, "database": "read-only"}
    except (psycopg.Error, OSError):
        pass
    response.status_code = 503
    return {"ok": False}
