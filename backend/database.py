import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "awaaztwin.db"

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                room_id TEXT,
                occupied INTEGER,
                lux REAL,
                lights_on INTEGER,
                tank_percent REAL,
                tank_litres REAL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                severity TEXT,
                source TEXT,
                message TEXT
            )
        """)

def save_reading(room, tank_percent, tank_litres):
    with connect() as conn:
        conn.execute(
            "INSERT INTO readings(room_id, occupied, lux, lights_on, tank_percent, tank_litres) VALUES(?,?,?,?,?,?)",
            (room["id"], int(room["occupied"]), room["lux"], int(room["lights_on"]), tank_percent, tank_litres)
        )

def add_event(severity, source, message):
    with connect() as conn:
        conn.execute(
            "INSERT INTO events(severity, source, message) VALUES(?,?,?)",
            (severity, source, message)
        )

def latest_events(limit=30):
    with connect() as conn:
        rows = conn.execute(
            "SELECT timestamp, severity, source, message FROM events ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

def recent_readings(limit=60):
    with connect() as conn:
        rows = conn.execute(
            "SELECT timestamp, room_id, occupied, lux, lights_on, tank_percent, tank_litres FROM readings ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
