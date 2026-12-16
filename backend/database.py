
import sqlite3
from pathlib import Path
from datetime import datetime


# ==========================================================
# DATABASE LOCATION
# ==========================================================

DB_PATH = Path(__file__).resolve().parent.parent / "awaaztwin.db"


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ==========================================================
# INITIALIZE DATABASE TABLES
# ==========================================================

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
                tank_litres REAL,
                source TEXT DEFAULT 'simulation'
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS water_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                tank_percent REAL NOT NULL,
                tank_litres REAL NOT NULL,
                distance_cm REAL,
                depth_cm REAL,
                source TEXT DEFAULT 'simulation'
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

        # Safely migrate existing classroom databases.
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(readings)"
            ).fetchall()
        }

        if "source" not in columns:
            conn.execute("""
                ALTER TABLE readings
                ADD COLUMN source TEXT DEFAULT 'simulation'
            """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_water_timestamp
            ON water_readings(timestamp)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_room_timestamp
            ON readings(room_id, timestamp)
        """)


# ==========================================================
# SAVE CLASSROOM READING
# ==========================================================

def save_reading(
    room,
    tank_percent=None,
    tank_litres=None,
    timestamp=None,
    source="simulation"
):

    with connect() as conn:

        conn.execute(
            """
            INSERT INTO readings(
                timestamp,
                room_id,
                occupied,
                lux,
                lights_on,
                tank_percent,
                tank_litres,
                source
            )
            VALUES(?,?,?,?,?,?,?,?)
            """,
            (
                timestamp or datetime.now().astimezone().isoformat(timespec="seconds"),
                room["id"],
                int(room["occupied"]),
                float(room["lux"]),
                int(room["lights_on"]),
                tank_percent,
                tank_litres,
                source
            )
        )


# ==========================================================
# SAVE WATER SENSOR READING
# ==========================================================

def save_water_reading(
    tank,
    timestamp=None,
    source="simulation"
):

    with connect() as conn:

        conn.execute(
            """
            INSERT INTO water_readings(
                timestamp,
                tank_percent,
                tank_litres,
                distance_cm,
                depth_cm,
                source
            )
            VALUES(?,?,?,?,?,?)
            """,
            (
                timestamp or datetime.now().astimezone().isoformat(timespec="seconds"),
                float(tank["percent"]),
                float(tank["litres"]),
                tank.get("distance_cm"),
                tank.get("depth_cm"),
                source
            )
        )


# ==========================================================
# SAVE SYSTEM EVENT
# ==========================================================

def add_event(severity, source, message):

    with connect() as conn:

        conn.execute(
            """
            INSERT INTO events(severity, source, message)
            VALUES(?,?,?)
            """,
            (severity, source, message)
        )


# ==========================================================
# FETCH LATEST EVENTS
# ==========================================================

def latest_events(limit=30):

    with connect() as conn:

        rows = conn.execute(
            """
            SELECT timestamp, severity, source, message
            FROM events
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

        return [dict(row) for row in rows]


# ==========================================================
# FETCH CLASSROOM HISTORY - CHRONOLOGICAL
# ==========================================================

def recent_readings(limit=500):

    with connect() as conn:

        rows = conn.execute(
            """
            SELECT timestamp, room_id, occupied, lux, lights_on,
                   tank_percent, tank_litres, source
            FROM (
                SELECT *
                FROM readings
                ORDER BY id DESC
                LIMIT ?
            )
            ORDER BY id ASC
            """,
            (limit,)
        ).fetchall()

        return [dict(row) for row in rows]


# ==========================================================
# FETCH WATER HISTORY - CHRONOLOGICAL
# ==========================================================

def recent_water_readings(limit=500):

    with connect() as conn:

        rows = conn.execute(
            """
            SELECT timestamp, tank_percent, tank_litres,
                   distance_cm, depth_cm, source
            FROM (
                SELECT *
                FROM water_readings
                ORDER BY id DESC
                LIMIT ?
            )
            ORDER BY id ASC
            """,
            (limit,)
        ).fetchall()

        return [dict(row) for row in rows]


# ==========================================================
# COUNT WATER READINGS
# ==========================================================

def water_reading_count():

    with connect() as conn:

        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM water_readings
            """
        ).fetchone()

        return row["total"]


