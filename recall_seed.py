"""
Script de données de démonstration.
Lance : python recall_seed.py
"""

from recall.models import init_db, get_db

def seed():
    init_db()
    with get_db() as conn:
        # Contremaîtres
        conn.executemany(
            "INSERT OR IGNORE INTO supervisors (name, phone) VALUES (?, ?)",
            [
                ("Pierre Gagnon",  "+15141110001"),
                ("Marie Côté",     "+15141110002"),
                ("Jean-François Tremblay", "+15141110003"),
            ],
        )

        # Employés (ancienneté = nombre d'années de service)
        employees = [
            ("Robert Lévesque",   "+15141120001", 22, "Opérateur machinerie lourde,Voirie / déneigement"),
            ("Sylvie Bouchard",   "+15141120002", 18, "Cols bleus général,Parcs et espaces verts"),
            ("Denis Fortin",      "+15141120003", 15, "Aqueduc / égouts,Cols bleus général"),
            ("Michèle Lapointe",  "+15141120004", 13, "Voirie / déneigement,Cols bleus général"),
            ("Éric Dubois",       "+15141120005", 11, "Opérateur machinerie lourde"),
            ("Lucie Ouellet",     "+15141120006",  9, "Cols bleus général,Aqueduc / égouts"),
            ("Marcel Bergeron",   "+15141120007",  8, "Parcs et espaces verts,Cols bleus général"),
            ("Nathalie Pelletier","+15141120008",  6, "Voirie / déneigement,Aqueduc / égouts"),
            ("Alain Morin",       "+15141120009",  5, "Cols bleus général"),
            ("Isabelle Girard",   "+15141120010",  3, "Électricité municipale"),
        ]
        conn.executemany(
            "INSERT OR IGNORE INTO employees (name, phone, seniority, job_types) VALUES (?, ?, ?, ?)",
            employees,
        )

        # Sessions historiques pour simuler un historique de rappel
        past_sessions = [
            ("Voirie / déneigement",        "", "2025-12-15 02:30:00", 1, "filled"),
            ("Opérateur machinerie lourde", "", "2026-01-10 06:00:00", 1, "filled"),
            ("Aqueduc / égouts",            "", "2026-02-20 08:00:00", 2, "filled"),
            ("Opérateur machinerie lourde", "", "2026-03-05 04:00:00", 2, "filled"),
        ]
        for wt, desc, date, sup, status in past_sessions:
            conn.execute(
                """INSERT INTO recall_sessions
                   (work_type, description, scheduled_date, supervisor_id, status, filled_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (wt, desc, date, sup, status, date),
            )

        # Récupérer les IDs des sessions insérées
        session_ids = [
            r[0] for r in conn.execute(
                "SELECT id FROM recall_sessions WHERE status='filled' ORDER BY id"
            ).fetchall()
        ]

        if len(session_ids) >= 4:
            history = [
                (1, session_ids[0], "Voirie / déneigement",        "2025-12-15 02:30:00"),
                (1, session_ids[1], "Opérateur machinerie lourde", "2026-01-10 06:00:00"),
                (3, session_ids[2], "Aqueduc / égouts",             "2026-02-20 08:00:00"),
                (5, session_ids[3], "Opérateur machinerie lourde", "2026-03-05 04:00:00"),
            ]
            conn.executemany(
                """INSERT INTO recall_history (employee_id, session_id, work_type, recalled_at)
                   VALUES (?, ?, ?, ?)""",
                history,
            )

    print("✓ Données de démonstration insérées avec succès.")
    print("  → 3 contremaîtres, 10 employés, historique de rappel.")


if __name__ == "__main__":
    seed()
