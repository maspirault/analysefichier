"""
Database models and operations for the overtime recall application.
Uses SQLite via the sqlite3 module — no ORM to keep dependencies minimal.
"""

import sqlite3
import os
from datetime import datetime
from contextlib import contextmanager

DB_PATH = os.environ.get("RECALL_DB_PATH", "recall.db")


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS employees (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                phone       TEXT NOT NULL UNIQUE,
                seniority   INTEGER NOT NULL DEFAULT 0,
                job_types   TEXT NOT NULL DEFAULT '',
                is_active   INTEGER NOT NULL DEFAULT 1,
                notes       TEXT DEFAULT '',
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS supervisors (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                phone       TEXT NOT NULL UNIQUE,
                is_active   INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS recall_sessions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                work_type       TEXT NOT NULL,
                description     TEXT DEFAULT '',
                scheduled_date  TEXT NOT NULL,
                supervisor_id   INTEGER REFERENCES supervisors(id),
                sms_timeout_min INTEGER NOT NULL DEFAULT 10,
                call_timeout_sec INTEGER NOT NULL DEFAULT 30,
                status          TEXT NOT NULL DEFAULT 'pending',
                created_at      TEXT NOT NULL DEFAULT (datetime('now')),
                filled_at       TEXT
            );

            CREATE TABLE IF NOT EXISTS recall_attempts (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id      INTEGER NOT NULL REFERENCES recall_sessions(id),
                employee_id     INTEGER NOT NULL REFERENCES employees(id),
                position        INTEGER NOT NULL,
                status          TEXT NOT NULL DEFAULT 'pending',
                sms_sent_at     TEXT,
                call_sent_at    TEXT,
                responded_at    TEXT,
                twilio_sms_sid  TEXT,
                twilio_call_sid TEXT,
                created_at      TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS recall_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL REFERENCES employees(id),
                session_id  INTEGER NOT NULL REFERENCES recall_sessions(id),
                work_type   TEXT NOT NULL,
                recalled_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS job_types (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT NOT NULL UNIQUE,
                color   TEXT NOT NULL DEFAULT '#6B7280'
            );
        """)
        _seed_job_types(conn)


def _seed_job_types(conn):
    defaults = [
        ("Opérateur machinerie lourde", "#EF4444"),
        ("Cols bleus général", "#3B82F6"),
        ("Aqueduc / égouts", "#10B981"),
        ("Voirie / déneigement", "#F59E0B"),
        ("Parcs et espaces verts", "#84CC16"),
        ("Électricité municipale", "#8B5CF6"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO job_types (name, color) VALUES (?, ?)", defaults
    )


# ---------------------------------------------------------------------------
# Employee queries
# ---------------------------------------------------------------------------

def get_all_employees(active_only=True):
    with get_db() as conn:
        sql = "SELECT * FROM employees"
        if active_only:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY seniority DESC, name"
        return [dict(r) for r in conn.execute(sql).fetchall()]


def get_employee(employee_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM employees WHERE id = ?", (employee_id,)
        ).fetchone()
        return dict(row) if row else None


def create_employee(name, phone, seniority, job_types, notes=""):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO employees (name, phone, seniority, job_types, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (name, phone, seniority, ",".join(job_types) if isinstance(job_types, list) else job_types, notes),
        )


def update_employee(employee_id, **fields):
    allowed = {"name", "phone", "seniority", "job_types", "is_active", "notes"}
    data = {k: v for k, v in fields.items() if k in allowed}
    if "job_types" in data and isinstance(data["job_types"], list):
        data["job_types"] = ",".join(data["job_types"])
    if not data:
        return
    set_clause = ", ".join(f"{k} = ?" for k in data)
    with get_db() as conn:
        conn.execute(
            f"UPDATE employees SET {set_clause} WHERE id = ?",
            (*data.values(), employee_id),
        )


def delete_employee(employee_id):
    with get_db() as conn:
        conn.execute("UPDATE employees SET is_active = 0 WHERE id = ?", (employee_id,))


# ---------------------------------------------------------------------------
# Recall ordering logic
# ---------------------------------------------------------------------------

def get_ordered_recall_list(work_type: str, session_id: int | None = None):
    """
    Return employees eligible for a recall, ordered by:
      1. Whether their job_types include the requested work_type (eligible first)
      2. Date of last recall for this work_type (oldest first — longest without TS)
      3. Seniority (highest seniority first as tiebreaker)

    Employees already contacted in the current session are excluded.
    """
    with get_db() as conn:
        excluded = set()
        if session_id:
            rows = conn.execute(
                "SELECT employee_id FROM recall_attempts WHERE session_id = ?",
                (session_id,),
            ).fetchall()
            excluded = {r["employee_id"] for r in rows}

        # Last recall date per employee for this work_type
        last_recall_sql = """
            SELECT employee_id, MAX(recalled_at) AS last_recalled
            FROM recall_history
            WHERE work_type = ?
            GROUP BY employee_id
        """
        last_recalls = {
            r["employee_id"]: r["last_recalled"]
            for r in conn.execute(last_recall_sql, (work_type,)).fetchall()
        }

        employees = conn.execute(
            "SELECT * FROM employees WHERE is_active = 1"
        ).fetchall()

        result = []
        for emp in employees:
            if emp["id"] in excluded:
                continue
            job_list = [j.strip() for j in emp["job_types"].split(",") if j.strip()]
            eligible = work_type in job_list
            last = last_recalls.get(emp["id"], "1900-01-01T00:00:00")
            result.append({
                **dict(emp),
                "job_types_list": job_list,
                "eligible": eligible,
                "last_recalled": last,
            })

        # Sort: eligible first, then oldest last recall, then seniority desc
        result.sort(
            key=lambda e: (
                0 if e["eligible"] else 1,
                e["last_recalled"],
                -e["seniority"],
            )
        )
        return result


# ---------------------------------------------------------------------------
# Session queries
# ---------------------------------------------------------------------------

def create_session(work_type, description, scheduled_date, supervisor_id, sms_timeout_min=10, call_timeout_sec=30):
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO recall_sessions
               (work_type, description, scheduled_date, supervisor_id, sms_timeout_min, call_timeout_sec, status)
               VALUES (?, ?, ?, ?, ?, ?, 'pending')""",
            (work_type, description, scheduled_date, supervisor_id, sms_timeout_min, call_timeout_sec),
        )
        return cur.lastrowid


def get_session(session_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT s.*, sup.name AS supervisor_name, sup.phone AS supervisor_phone
               FROM recall_sessions s
               LEFT JOIN supervisors sup ON s.supervisor_id = sup.id
               WHERE s.id = ?""",
            (session_id,),
        ).fetchone()
        return dict(row) if row else None


def get_all_sessions():
    with get_db() as conn:
        return [
            dict(r)
            for r in conn.execute(
                """SELECT s.*, sup.name AS supervisor_name
                   FROM recall_sessions s
                   LEFT JOIN supervisors sup ON s.supervisor_id = sup.id
                   ORDER BY s.created_at DESC"""
            ).fetchall()
        ]


def update_session_status(session_id, status):
    filled_at = datetime.utcnow().isoformat() if status == "filled" else None
    with get_db() as conn:
        if filled_at:
            conn.execute(
                "UPDATE recall_sessions SET status=?, filled_at=? WHERE id=?",
                (status, filled_at, session_id),
            )
        else:
            conn.execute(
                "UPDATE recall_sessions SET status=? WHERE id=?", (status, session_id)
            )


# ---------------------------------------------------------------------------
# Attempt queries
# ---------------------------------------------------------------------------

def create_attempt(session_id, employee_id, position):
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO recall_attempts (session_id, employee_id, position, status)
               VALUES (?, ?, ?, 'pending')""",
            (session_id, employee_id, position),
        )
        return cur.lastrowid


def get_attempt(attempt_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT a.*, e.name AS employee_name, e.phone AS employee_phone
               FROM recall_attempts a
               JOIN employees e ON a.employee_id = e.id
               WHERE a.id = ?""",
            (attempt_id,),
        ).fetchone()
        return dict(row) if row else None


def get_attempts_for_session(session_id):
    with get_db() as conn:
        return [
            dict(r)
            for r in conn.execute(
                """SELECT a.*, e.name AS employee_name, e.phone AS employee_phone
                   FROM recall_attempts a
                   JOIN employees e ON a.employee_id = e.id
                   WHERE a.session_id = ?
                   ORDER BY a.position""",
                (session_id,),
            ).fetchall()
        ]


def get_active_attempt(session_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT a.*, e.name AS employee_name, e.phone AS employee_phone
               FROM recall_attempts a
               JOIN employees e ON a.employee_id = e.id
               WHERE a.session_id = ? AND a.status IN ('pending','sms_sent','call_sent')
               ORDER BY a.position LIMIT 1""",
            (session_id,),
        ).fetchone()
        return dict(row) if row else None


def update_attempt(attempt_id, **fields):
    allowed = {
        "status", "sms_sent_at", "call_sent_at", "responded_at",
        "twilio_sms_sid", "twilio_call_sid",
    }
    data = {k: v for k, v in fields.items() if k in allowed}
    if not data:
        return
    set_clause = ", ".join(f"{k} = ?" for k in data)
    with get_db() as conn:
        conn.execute(
            f"UPDATE recall_attempts SET {set_clause} WHERE id = ?",
            (*data.values(), attempt_id),
        )


def record_recall_history(employee_id, session_id, work_type):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO recall_history (employee_id, session_id, work_type)
               VALUES (?, ?, ?)""",
            (employee_id, session_id, work_type),
        )


# ---------------------------------------------------------------------------
# Supervisor queries
# ---------------------------------------------------------------------------

def get_all_supervisors():
    with get_db() as conn:
        return [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM supervisors WHERE is_active = 1 ORDER BY name"
            ).fetchall()
        ]


def create_supervisor(name, phone):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO supervisors (name, phone) VALUES (?, ?)", (name, phone)
        )


def get_job_types():
    with get_db() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM job_types ORDER BY name").fetchall()]
