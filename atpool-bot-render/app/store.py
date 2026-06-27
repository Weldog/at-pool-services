"""
Local SQLite store. Schema mirrors the Parse `Lead` and `ConversationLog` classes
from Reggie's handoff doc 1:1, so swapping to Parse/Back4App later is a drop-in.
"""
import sqlite3
import json
import os
from datetime import datetime, timezone

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "leads.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS Lead (
            objectId          INTEGER PRIMARY KEY AUTOINCREMENT,
            firstName         TEXT,
            lastName          TEXT,
            phone             TEXT,
            email             TEXT,
            zipCode           TEXT,
            serviceInterested TEXT,           -- JSON array
            leadTier          TEXT,
            urgency           TEXT,
            poolAge           INTEGER,
            additionalNotes   TEXT,
            leadSource        TEXT DEFAULT 'CHATBOT_WEBSITE',
            status            TEXT DEFAULT 'NEW',
            assignedTo        TEXT DEFAULT 'reggie@atpoolservices.com',
            createdAt         TEXT
        );
        CREATE TABLE IF NOT EXISTS ConversationLog (
            objectId   INTEGER PRIMARY KEY AUTOINCREMENT,
            leadId     INTEGER,
            transcript TEXT,                  -- JSON array of {role, content}
            createdAt  TEXT,
            FOREIGN KEY (leadId) REFERENCES Lead(objectId)
        );
        """)


def save_lead(data: dict) -> int:
    fields = ["firstName", "lastName", "phone", "email", "zipCode",
              "serviceInterested", "leadTier", "urgency", "poolAge", "additionalNotes"]
    row = {k: data.get(k) for k in fields}
    if isinstance(row["serviceInterested"], list):
        row["serviceInterested"] = json.dumps(row["serviceInterested"])
    created = datetime.now(timezone.utc).isoformat()
    cols = fields + ["createdAt"]
    vals = [row[k] for k in fields] + [created]
    with _conn() as c:
        cur = c.execute(
            f"INSERT INTO Lead ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
            vals)
        return cur.lastrowid


def save_transcript(lead_id, messages):
    with _conn() as c:
        c.execute(
            "INSERT INTO ConversationLog (leadId, transcript, createdAt) VALUES (?, ?, ?)",
            (lead_id, json.dumps(messages), datetime.now(timezone.utc).isoformat()))


def all_leads():
    with _conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM Lead ORDER BY createdAt DESC")]
