"""
Flask Blueprint for the overtime recall application.
  /recall/           → main SPA page
  /recall/api/*      → JSON REST API
"""

import logging
from flask import Blueprint, jsonify, request, render_template_string

from recall import models, engine

logger = logging.getLogger(__name__)

bp = Blueprint("recall", __name__, url_prefix="/recall")


# ---------------------------------------------------------------------------
# SPA entry point
# ---------------------------------------------------------------------------

@bp.route("/")
@bp.route("/sessions")
@bp.route("/employees")
@bp.route("/supervisors")
@bp.route("/list-types")
def index():
    with open("recall/templates/index.html", encoding="utf-8") as f:
        return render_template_string(f.read())


# ---------------------------------------------------------------------------
# OT List Types
# ---------------------------------------------------------------------------

@bp.get("/api/ot-list-types")
def api_list_types():
    return jsonify(models.get_all_list_types())


@bp.post("/api/ot-list-types")
def api_create_list_type():
    data = request.json or {}
    if not data.get("code") or not data.get("name"):
        return jsonify({"error": "Champs requis : code, name"}), 400
    with models.get_db() as conn:
        cur = conn.execute(
            "INSERT INTO ot_list_types (code, name, description) VALUES (?, ?, ?)",
            (data["code"], data["name"], data.get("description", ""))
        )
        return jsonify({"id": cur.lastrowid}), 201


@bp.get("/api/ot-list-types/<int:list_type_id>")
def api_get_list_type(list_type_id):
    lt = models.get_list_type(list_type_id)
    if not lt:
        return jsonify({"error": "Type de liste introuvable"}), 404
    return jsonify(lt)


@bp.get("/api/ot-list-types/<int:list_type_id>/members")
def api_list_type_members(list_type_id):
    work_sector = request.args.get("work_sector")
    members = models.get_list_type_members(list_type_id, work_sector)
    return jsonify(members)


# ---------------------------------------------------------------------------
# Employees
# ---------------------------------------------------------------------------

@bp.get("/api/employees")
def api_list_employees():
    active_only = request.args.get("active_only", "true").lower() != "false"
    return jsonify(models.get_all_employees(active_only=active_only))


@bp.post("/api/employees")
def api_create_employee():
    data = request.json or {}
    if not data.get("last_name") or not data.get("first_name"):
        return jsonify({"error": "Champs requis : last_name, first_name"}), 400
    emp_id = models.create_employee(
        last_name=data["last_name"],
        first_name=data["first_name"],
        phone1=data.get("phone1"),
        phone2=data.get("phone2"),
        hire_date=data.get("hire_date"),
        hire_seq=int(data.get("hire_seq", 1)),
        last_recall_date=data.get("last_recall_date"),
        statut=data.get("statut", "annuel"),
        restriction=data.get("restriction"),
        notes=data.get("notes"),
    )
    return jsonify({"id": emp_id}), 201


@bp.get("/api/employees/<int:employee_id>")
def api_get_employee(employee_id):
    emp = models.get_employee(employee_id)
    if not emp:
        return jsonify({"error": "Employé introuvable"}), 404
    return jsonify(emp)


@bp.put("/api/employees/<int:employee_id>")
def api_update_employee(employee_id):
    data = request.json or {}
    models.update_employee(employee_id, **data)
    return jsonify({"ok": True})


@bp.delete("/api/employees/<int:employee_id>")
def api_delete_employee(employee_id):
    models.delete_employee(employee_id)
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# Supervisors
# ---------------------------------------------------------------------------

@bp.get("/api/supervisors")
def api_list_supervisors():
    return jsonify(models.get_all_supervisors())


@bp.post("/api/supervisors")
def api_create_supervisor():
    data = request.json or {}
    if not data.get("name"):
        return jsonify({"error": "Champ requis : name"}), 400
    sup_id = models.create_supervisor(
        data["name"],
        phone=data.get("phone"),
        cellphone=data.get("cellphone"),
    )
    return jsonify({"id": sup_id}), 201


@bp.get("/api/supervisors/<int:supervisor_id>")
def api_get_supervisor(supervisor_id):
    sup = models.get_supervisor(supervisor_id)
    if not sup:
        return jsonify({"error": "Contremaître introuvable"}), 404
    return jsonify(sup)


@bp.get("/api/guard-schedule")
def api_guard_schedule():
    return jsonify(models.get_guard_schedule())


@bp.get("/api/guard-schedule/current")
def api_current_guard():
    guard = models.get_current_guard()
    return jsonify(guard or {})


# ---------------------------------------------------------------------------
# Recall sessions
# ---------------------------------------------------------------------------

@bp.get("/api/sessions")
def api_list_sessions():
    return jsonify(models.get_all_sessions())


@bp.post("/api/sessions")
def api_create_session():
    data = request.json or {}
    required = ("list_type_id", "work_sector", "work_date")
    if not all(k in data for k in required):
        return jsonify({"error": "Champs requis : list_type_id, work_sector, work_date"}), 400

    session_id = models.create_session(
        list_type_id=int(data["list_type_id"]),
        work_sector=data["work_sector"],
        work_date=data["work_date"],
        ot_start_time=data.get("ot_start_time"),
        description=data.get("description", ""),
        supervisor_id=data.get("supervisor_id"),
    )
    return jsonify({"id": session_id}), 201


@bp.get("/api/sessions/<int:session_id>")
def api_get_session(session_id):
    session = models.get_session(session_id)
    if not session:
        return jsonify({"error": "Session introuvable"}), 404
    return jsonify(session)


@bp.post("/api/sessions/<int:session_id>/start")
def api_start_session(session_id):
    try:
        engine.start_recall_session(session_id)
        return jsonify({"ok": True})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@bp.post("/api/sessions/<int:session_id>/cancel")
def api_cancel_session(session_id):
    models.update_session_status(session_id, "cancelled")
    return jsonify({"ok": True})


@bp.post("/api/sessions/<int:session_id>/complete")
def api_complete_session(session_id):
    models.update_session_status(session_id, "filled")
    return jsonify({"ok": True})


@bp.get("/api/sessions/<int:session_id>/ordered-list")
def api_ordered_list(session_id):
    """Return the ordered recall list for a session."""
    session = models.get_session(session_id)
    if not session:
        return jsonify({"error": "Session introuvable"}), 404
    ordered = models.get_ordered_recall_list(session_id)
    return jsonify(ordered)


@bp.get("/api/sessions/<int:session_id>/call-log")
def api_session_call_log(session_id):
    return jsonify(models.get_call_log_for_session(session_id))


@bp.post("/api/sessions/<int:session_id>/next-call")
def api_next_call(session_id):
    """
    Create the next call log entry for a specific employee.
    Body: { employee_id, phone_used, recours_level, called_by?, notes? }
    """
    data = request.json or {}
    required = ("employee_id", "phone_used", "recours_level")
    if not all(k in data for k in required):
        return jsonify({"error": "Champs requis : employee_id, phone_used, recours_level"}), 400

    try:
        call_log_id = engine.create_next_call_entry(
            session_id=session_id,
            employee_id=int(data["employee_id"]),
            phone_used=data["phone_used"],
            recours_level=int(data["recours_level"]),
            called_by=data.get("called_by"),
            notes=data.get("notes"),
        )
        return jsonify({"id": call_log_id}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


# ---------------------------------------------------------------------------
# Call log
# ---------------------------------------------------------------------------

@bp.get("/api/call-log/<int:call_log_id>")
def api_get_call_log(call_log_id):
    entry = models.get_call_log_entry(call_log_id)
    if not entry:
        return jsonify({"error": "Entrée introuvable"}), 404
    return jsonify(entry)


@bp.put("/api/call-log/<int:call_log_id>")
def api_update_call_log(call_log_id):
    """
    Record a response for a call log entry.
    Body: { response: 'O'|'RE'|'PR'|'TA', called_by?: str, notes?: str }
    """
    data = request.json or {}
    response = data.get("response")
    if response not in ("O", "RE", "PR", "TA"):
        return jsonify({"error": "Réponse invalide. Valeurs: O, RE, PR, TA"}), 400

    try:
        engine.record_response(
            call_log_id=call_log_id,
            response=response,
            called_by=data.get("called_by"),
            notes=data.get("notes"),
        )
        # Check if we should try phone2
        phone2_log_id = None
        if response == "PR":
            phone2_log_id = engine.handle_pr_try_phone2(
                call_log_id, called_by=data.get("called_by")
            )
        return jsonify({"ok": True, "phone2_call_log_id": phone2_log_id})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


# ---------------------------------------------------------------------------
# OT list members management
# ---------------------------------------------------------------------------

@bp.post("/api/ot-list-types/<int:list_type_id>/members")
def api_add_member(list_type_id):
    data = request.json or {}
    if not data.get("employee_id"):
        return jsonify({"error": "Champ requis : employee_id"}), 400
    member_id = models.add_list_member(
        list_type_id=list_type_id,
        employee_id=int(data["employee_id"]),
        home_sector=data.get("home_sector"),
        recours_level=int(data.get("recours_level", 1)),
        sub_role=data.get("sub_role"),
    )
    return jsonify({"id": member_id}), 201


@bp.delete("/api/ot-list-types/<int:list_type_id>/members/<int:employee_id>")
def api_remove_member(list_type_id, employee_id):
    sub_role = request.args.get("sub_role")
    models.remove_list_member(list_type_id, employee_id, sub_role)
    return jsonify({"ok": True})
