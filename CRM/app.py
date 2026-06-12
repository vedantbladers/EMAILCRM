import sqlite3
import json
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

DB = "crm.db"


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id TEXT UNIQUE,
            sender TEXT,
            subject TEXT,
            body TEXT,
            timestamp TEXT,
            status TEXT DEFAULT 'new'
        )
    """)
    conn.commit()
    conn.close()


@app.on_event("startup")
def startup():
    init_db()


@app.get("/", response_class=HTMLResponse)
def index():
    return open("index.html").read()


@app.post("/api/ingest")
def ingest(data: dict):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO emails (message_id, sender, subject, body, timestamp) VALUES (?, ?, ?, ?, ?)",
            (data["message_id"], data["sender"], data.get("subject", ""), data.get("body", ""), data["timestamp"]),
        )
        conn.commit()
        return {"status": "ok"}
    except sqlite3.IntegrityError:
        return {"status": "duplicate"}
    finally:
        conn.close()


@app.get("/api/emails")
def list_emails():
    conn = get_db()
    rows = conn.execute("SELECT * FROM emails ORDER BY timestamp DESC").fetchall()
    conn.close()
    return [{"id": r["id"], "sender": r["sender"], "subject": r["subject"], "body": r["body"], "timestamp": r["timestamp"], "status": r["status"]} for r in rows]


@app.get("/api/emails/{email_id}")
def get_email(email_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM emails WHERE id = ?", (email_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Not found")
    return {"id": row["id"], "sender": row["sender"], "subject": row["subject"], "body": row["body"], "timestamp": row["timestamp"], "status": row["status"]}


@app.post("/api/seed")
def seed():
    with open("email-data-advanced.json") as f:
        emails = json.load(f)
    conn = get_db()
    count = 0
    for e in emails:
        try:
            conn.execute(
                "INSERT INTO emails (message_id, sender, subject, body, timestamp) VALUES (?, ?, ?, ?, ?)",
                (e["message_id"], e["sender"], e.get("subject", ""), e.get("body", ""), e["timestamp"]),
            )
            count += 1
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    conn.close()
    return {"seeded": count}
