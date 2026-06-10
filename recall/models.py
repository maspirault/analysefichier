"""
Database models and operations for the overtime recall application.
Uses SQLite via the sqlite3 module — no ORM to keep dependencies minimal.

Business rules implemented:
- last_recall_date is GLOBAL per employee (shows in all lists)
- Non-joinable (PR) = tour passé → last_recall_date = call date
- Refus (RE) = tour passé → last_recall_date = call date
- Travail ailleurs (TA) = tour passé → last_recall_date = call date
- Accepté (O) → last_recall_date = work date of session
- 3 recours levels based on home_sector vs work_sector
- Restrictions: arret_travail, preretraite, travaux_legers block contact
- autre_emploi = included but flagged
"""

import sqlite3
import os
from datetime import datetime, date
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
                id                      INTEGER PRIMARY KEY AUTOINCREMENT,
                last_name               TEXT NOT NULL,
                first_name              TEXT NOT NULL,
                phone1                  TEXT,
                phone2                  TEXT,
                hire_date               TEXT,
                hire_seq                INTEGER NOT NULL DEFAULT 1,
                last_recall_date        TEXT,
                statut                  TEXT DEFAULT 'annuel',
                rempl_note              TEXT,
                restriction             TEXT,
                formation_signaleur     INTEGER NOT NULL DEFAULT 0,
                formation_espace_clos   INTEGER NOT NULL DEFAULT 0,
                formation_scie          INTEGER NOT NULL DEFAULT 0,
                permis_classe           TEXT,
                is_active               INTEGER NOT NULL DEFAULT 1,
                notes                   TEXT
            );

            CREATE TABLE IF NOT EXISTS ot_list_types (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                code        INTEGER NOT NULL UNIQUE,
                name        TEXT NOT NULL,
                description TEXT
            );

            CREATE TABLE IF NOT EXISTS ot_list_members (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                list_type_id    INTEGER NOT NULL REFERENCES ot_list_types(id),
                employee_id     INTEGER NOT NULL REFERENCES employees(id),
                home_sector     TEXT,
                recours_level   INTEGER NOT NULL DEFAULT 1,
                sub_role        TEXT,
                UNIQUE(list_type_id, employee_id, sub_role, home_sector)
            );

            CREATE TABLE IF NOT EXISTS supervisors (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                phone       TEXT,
                cellphone   TEXT,
                is_active   INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS guard_schedule (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                week_start      TEXT NOT NULL,
                week_end        TEXT NOT NULL,
                supervisor_id   INTEGER NOT NULL REFERENCES supervisors(id)
            );

            CREATE TABLE IF NOT EXISTS recall_sessions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                list_type_id    INTEGER NOT NULL REFERENCES ot_list_types(id),
                work_sector     TEXT NOT NULL,
                work_date       TEXT NOT NULL,
                ot_start_time   TEXT,
                description     TEXT DEFAULT '',
                supervisor_id   INTEGER REFERENCES supervisors(id),
                status          TEXT NOT NULL DEFAULT 'pending',
                created_at      TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS call_log (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id      INTEGER NOT NULL REFERENCES recall_sessions(id),
                employee_id     INTEGER NOT NULL REFERENCES employees(id),
                attempt_order   INTEGER NOT NULL DEFAULT 1,
                recours_level   INTEGER,
                called_at       TEXT NOT NULL DEFAULT (datetime('now')),
                work_date       TEXT,
                ot_start_time   TEXT,
                phone_used      TEXT,
                response        TEXT,
                called_by       TEXT,
                notes           TEXT
            );
        """)


# ---------------------------------------------------------------------------
# Employee queries
# ---------------------------------------------------------------------------

def get_all_employees(active_only=True):
    with get_db() as conn:
        sql = "SELECT * FROM employees"
        if active_only:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY last_name, first_name"
        return [dict(r) for r in conn.execute(sql).fetchall()]


def get_employee(employee_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM employees WHERE id = ?", (employee_id,)
        ).fetchone()
        return dict(row) if row else None


def create_employee(last_name, first_name, phone1=None, phone2=None,
                    hire_date=None, hire_seq=1, last_recall_date=None,
                    statut='annuel', restriction=None, notes=None):
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO employees
               (last_name, first_name, phone1, phone2, hire_date, hire_seq,
                last_recall_date, statut, restriction, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (last_name, first_name, phone1, phone2, hire_date, hire_seq,
             last_recall_date, statut, restriction, notes),
        )
        return cur.lastrowid


def update_employee(employee_id, **fields):
    allowed = {
        "last_name", "first_name", "phone1", "phone2", "hire_date", "hire_seq",
        "last_recall_date", "statut", "rempl_note", "restriction",
        "formation_signaleur", "formation_espace_clos", "formation_scie",
        "permis_classe", "is_active", "notes"
    }
    data = {k: v for k, v in fields.items() if k in allowed}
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
# OT List Types
# ---------------------------------------------------------------------------

def get_all_list_types():
    with get_db() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM ot_list_types ORDER BY code"
        ).fetchall()]


def get_list_type(list_type_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM ot_list_types WHERE id = ?", (list_type_id,)
        ).fetchone()
        return dict(row) if row else None


def get_list_type_members(list_type_id, work_sector=None):
    """Get members of a list type with employee details."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT m.*, e.last_name, e.first_name, e.phone1, e.phone2,
                      e.hire_date, e.hire_seq, e.last_recall_date, e.statut,
                      e.restriction, e.is_active
               FROM ot_list_members m
               JOIN employees e ON m.employee_id = e.id
               WHERE m.list_type_id = ?
               ORDER BY m.recours_level, m.home_sector, e.last_recall_date, e.hire_date, e.hire_seq""",
            (list_type_id,)
        ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Recall ordering logic — core business rule
# ---------------------------------------------------------------------------

def get_ordered_recall_list(session_id):
    """
    Return employees eligible for a recall, ordered correctly per business rules.

    Effective recours calculation:
    - If home_sector == work_sector (or home_sector IS NULL): effective_recours = recours_level
    - If home_sector != work_sector and recours_level == 1: effective_recours = 2 (other sector)
    - If recours_level == 3: effective_recours = 3 (always)

    Exclusions:
    - Employees already contacted in this session
    - Employees with restriction IN ('arret_travail', 'preretraite', 'travaux_legers')
    - autre_emploi: included but flagged

    Sort: effective_recours ASC, last_recall_date ASC NULLS FIRST, hire_date ASC, hire_seq ASC
    """
    with get_db() as conn:
        session = conn.execute(
            "SELECT * FROM recall_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if not session:
            return []

        work_sector = session["work_sector"]
        list_type_id = session["list_type_id"]

        # Already contacted employees in this session
        contacted = {
            r["employee_id"] for r in conn.execute(
                "SELECT DISTINCT employee_id FROM call_log WHERE session_id = ?",
                (session_id,)
            ).fetchall()
        }

        # Get all members of this list type with employee info
        members = conn.execute(
            """SELECT m.*, e.last_name, e.first_name, e.phone1, e.phone2,
                      e.hire_date, e.hire_seq, e.last_recall_date, e.statut,
                      e.restriction, e.is_active
               FROM ot_list_members m
               JOIN employees e ON m.employee_id = e.id
               WHERE m.list_type_id = ?
                 AND e.is_active = 1""",
            (list_type_id,)
        ).fetchall()

        result = []
        for m in members:
            emp_id = m["employee_id"]

            # Skip already contacted
            if emp_id in contacted:
                continue

            # Skip blocking restrictions
            restriction = m["restriction"]
            if restriction in ("arret_travail", "preretraite", "travaux_legers"):
                continue

            # Calculate effective recours
            home_sector = m["home_sector"]
            recours_level = m["recours_level"]

            if home_sector is None:
                # Applies to all sectors
                effective_recours = recours_level
            elif home_sector == work_sector:
                effective_recours = recours_level
            else:
                # Different sector
                if recours_level == 1:
                    effective_recours = 2  # Becomes 2nd recours when called from other sector
                elif recours_level == 3:
                    effective_recours = 3
                else:
                    effective_recours = recours_level

            last_recall = m["last_recall_date"] or "1900-01-01"
            hire_date = m["hire_date"] or "9999-12-31"

            result.append({
                "employee_id": emp_id,
                "last_name": m["last_name"],
                "first_name": m["first_name"],
                "phone1": m["phone1"],
                "phone2": m["phone2"],
                "hire_date": m["hire_date"],
                "hire_seq": m["hire_seq"],
                "last_recall_date": m["last_recall_date"],
                "statut": m["statut"],
                "restriction": restriction,
                "home_sector": home_sector,
                "recours_level": recours_level,
                "effective_recours": effective_recours,
                "sub_role": m["sub_role"],
                "flagged_autre_emploi": restriction == "autre_emploi",
                "_sort_recall": last_recall,
                "_sort_hire": hire_date,
                "_sort_seq": m["hire_seq"],
            })

        # Sort: effective_recours ASC, last_recall_date ASC (oldest first), hire_date ASC, hire_seq ASC
        result.sort(key=lambda e: (
            e["effective_recours"],
            e["_sort_recall"],
            e["_sort_hire"],
            e["_sort_seq"],
        ))

        return result


# ---------------------------------------------------------------------------
# Call log (replaces recall_attempts)
# ---------------------------------------------------------------------------

def create_call_log_entry(session_id, employee_id, recours_level, attempt_order,
                           work_date, ot_start_time, phone_used, called_by=None, notes=None):
    """Create a call log entry with response=None (pending)."""
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO call_log
               (session_id, employee_id, recours_level, attempt_order,
                called_at, work_date, ot_start_time, phone_used, response, called_by, notes)
               VALUES (?, ?, ?, ?, datetime('now'), ?, ?, ?, NULL, ?, ?)""",
            (session_id, employee_id, recours_level, attempt_order,
             work_date, ot_start_time, phone_used, called_by, notes),
        )
        return cur.lastrowid


def record_call_response(call_log_id, response, called_by=None, notes=None):
    """
    Record the response for a call and update employee.last_recall_date.

    Business rules:
    - 'O' (accepted): last_recall_date = work_date of the session
    - 'RE', 'PR', 'TA': last_recall_date = today (date of the call)
    """
    with get_db() as conn:
        log = conn.execute(
            "SELECT * FROM call_log WHERE id = ?", (call_log_id,)
        ).fetchone()
        if not log:
            return False

        # Update the call log entry
        updates = {"response": response}
        if called_by is not None:
            updates["called_by"] = called_by
        if notes is not None:
            updates["notes"] = notes

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(
            f"UPDATE call_log SET {set_clause} WHERE id = ?",
            (*updates.values(), call_log_id),
        )

        # Update employee last_recall_date (global rule)
        today = date.today().isoformat()
        if response == "O":
            # last_recall_date = work date of the session
            new_recall_date = log["work_date"] or today
        else:
            # PR, RE, TA → tour passé → date of the call
            new_recall_date = today

        conn.execute(
            "UPDATE employees SET last_recall_date = ? WHERE id = ?",
            (new_recall_date, log["employee_id"]),
        )
        return True


def get_call_log_for_session(session_id):
    """Get all call log entries for a session with employee details."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT cl.*, e.last_name, e.first_name, e.phone1, e.phone2,
                      lt.code AS list_code, lt.name AS list_name
               FROM call_log cl
               JOIN employees e ON cl.employee_id = e.id
               JOIN recall_sessions rs ON cl.session_id = rs.id
               JOIN ot_list_types lt ON rs.list_type_id = lt.id
               WHERE cl.session_id = ?
               ORDER BY cl.attempt_order, cl.called_at""",
            (session_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_call_log_entry(call_log_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT cl.*, e.last_name, e.first_name, e.phone1, e.phone2
               FROM call_log cl
               JOIN employees e ON cl.employee_id = e.id
               WHERE cl.id = ?""",
            (call_log_id,)
        ).fetchone()
        return dict(row) if row else None


# ---------------------------------------------------------------------------
# Session queries
# ---------------------------------------------------------------------------

def create_session(list_type_id, work_sector, work_date, ot_start_time=None,
                   description='', supervisor_id=None):
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO recall_sessions
               (list_type_id, work_sector, work_date, ot_start_time, description,
                supervisor_id, status)
               VALUES (?, ?, ?, ?, ?, ?, 'pending')""",
            (list_type_id, work_sector, work_date, ot_start_time,
             description, supervisor_id),
        )
        return cur.lastrowid


def get_session(session_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT s.*, lt.code AS list_code, lt.name AS list_name,
                      sup.name AS supervisor_name, sup.phone AS supervisor_phone,
                      sup.cellphone AS supervisor_cellphone
               FROM recall_sessions s
               JOIN ot_list_types lt ON s.list_type_id = lt.id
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
                """SELECT s.*, lt.code AS list_code, lt.name AS list_name,
                          sup.name AS supervisor_name
                   FROM recall_sessions s
                   JOIN ot_list_types lt ON s.list_type_id = lt.id
                   LEFT JOIN supervisors sup ON s.supervisor_id = sup.id
                   ORDER BY s.created_at DESC"""
            ).fetchall()
        ]


def update_session_status(session_id, status):
    with get_db() as conn:
        conn.execute(
            "UPDATE recall_sessions SET status = ? WHERE id = ?",
            (status, session_id),
        )


# ---------------------------------------------------------------------------
# Supervisor queries
# ---------------------------------------------------------------------------

def get_all_supervisors(active_only=True):
    with get_db() as conn:
        sql = "SELECT * FROM supervisors"
        if active_only:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY name"
        return [dict(r) for r in conn.execute(sql).fetchall()]


def create_supervisor(name, phone=None, cellphone=None):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO supervisors (name, phone, cellphone) VALUES (?, ?, ?)",
            (name, phone, cellphone)
        )
        return cur.lastrowid


def get_supervisor(supervisor_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM supervisors WHERE id = ?", (supervisor_id,)
        ).fetchone()
        return dict(row) if row else None


# ---------------------------------------------------------------------------
# Guard schedule
# ---------------------------------------------------------------------------

def get_guard_schedule():
    with get_db() as conn:
        rows = conn.execute(
            """SELECT gs.*, sup.name AS supervisor_name,
                      sup.phone AS supervisor_phone,
                      sup.cellphone AS supervisor_cellphone
               FROM guard_schedule gs
               JOIN supervisors sup ON gs.supervisor_id = sup.id
               ORDER BY gs.week_start DESC"""
        ).fetchall()
        return [dict(r) for r in rows]


def create_guard_week(week_start, week_end, supervisor_id):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO guard_schedule (week_start, week_end, supervisor_id) VALUES (?, ?, ?)",
            (week_start, week_end, supervisor_id)
        )
        return cur.lastrowid


def get_current_guard():
    """Get the supervisor on guard for today."""
    today = date.today().isoformat()
    with get_db() as conn:
        row = conn.execute(
            """SELECT gs.*, sup.name AS supervisor_name,
                      sup.phone AS supervisor_phone,
                      sup.cellphone AS supervisor_cellphone
               FROM guard_schedule gs
               JOIN supervisors sup ON gs.supervisor_id = sup.id
               WHERE gs.week_start <= ? AND gs.week_end >= ?
               LIMIT 1""",
            (today, today)
        ).fetchone()
        return dict(row) if row else None


# ---------------------------------------------------------------------------
# OT list member CRUD
# ---------------------------------------------------------------------------

def add_list_member(list_type_id, employee_id, home_sector=None,
                    recours_level=1, sub_role=None):
    with get_db() as conn:
        cur = conn.execute(
            """INSERT OR IGNORE INTO ot_list_members
               (list_type_id, employee_id, home_sector, recours_level, sub_role)
               VALUES (?, ?, ?, ?, ?)""",
            (list_type_id, employee_id, home_sector, recours_level, sub_role)
        )
        return cur.lastrowid


def remove_list_member(list_type_id, employee_id, sub_role=None):
    with get_db() as conn:
        if sub_role:
            conn.execute(
                "DELETE FROM ot_list_members WHERE list_type_id=? AND employee_id=? AND sub_role=?",
                (list_type_id, employee_id, sub_role)
            )
        else:
            conn.execute(
                "DELETE FROM ot_list_members WHERE list_type_id=? AND employee_id=? AND sub_role IS NULL",
                (list_type_id, employee_id)
            )
