"""
Flask Blueprint that registers all recall-app routes:
  /recall/           → main SPA page
  /recall/api/*      → JSON REST API
  /recall/webhooks/* → Twilio callbacks
"""

import logging
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request, render_template_string

from recall import models, engine, twilio_service

logger = logging.getLogger(__name__)

bp = Blueprint("recall", __name__, url_prefix="/recall")


# ---------------------------------------------------------------------------
# SPA entry point
# ---------------------------------------------------------------------------

@bp.route("/")
@bp.route("/sessions")
@bp.route("/employees")
@bp.route("/supervisors")
def index():
    with open("recall/templates/index.html") as f:
        return render_template_string(f.read())


# ---------------------------------------------------------------------------
# Job types
# ---------------------------------------------------------------------------

@bp.get("/api/job-types")
def api_job_types():
    return jsonify(models.get_job_types())


# ---------------------------------------------------------------------------
# Employees
# ---------------------------------------------------------------------------

@bp.get("/api/employees")
def api_list_employees():
    return jsonify(models.get_all_employees())


@bp.post("/api/employees")
def api_create_employee():
    data = request.json or {}
    required = ("name", "phone", "seniority")
    if not all(k in data for k in required):
        return jsonify({"error": "Champs requis : name, phone, seniority"}), 400
    models.create_employee(
        name=data["name"],
        phone=data["phone"],
        seniority=int(data["seniority"]),
        job_types=data.get("job_types", []),
        notes=data.get("notes", ""),
    )
    return jsonify({"ok": True}), 201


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
    if not data.get("name") or not data.get("phone"):
        return jsonify({"error": "Champs requis : name, phone"}), 400
    models.create_supervisor(data["name"], data["phone"])
    return jsonify({"ok": True}), 201


# ---------------------------------------------------------------------------
# Recall sessions
# ---------------------------------------------------------------------------

@bp.get("/api/sessions")
def api_list_sessions():
    return jsonify(models.get_all_sessions())


@bp.post("/api/sessions")
def api_create_session():
    data = request.json or {}
    required = ("work_type", "scheduled_date", "supervisor_id")
    if not all(k in data for k in required):
        return jsonify({"error": "Champs requis : work_type, scheduled_date, supervisor_id"}), 400

    session_id = models.create_session(
        work_type=data["work_type"],
        description=data.get("description", ""),
        scheduled_date=data["scheduled_date"],
        supervisor_id=data["supervisor_id"],
        sms_timeout_min=int(data.get("sms_timeout_min", 10)),
        call_timeout_sec=int(data.get("call_timeout_sec", 30)),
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


@bp.get("/api/sessions/<int:session_id>/attempts")
def api_session_attempts(session_id):
    return jsonify(models.get_attempts_for_session(session_id))


@bp.get("/api/sessions/<int:session_id>/recall-list")
def api_recall_list(session_id):
    """Preview the ordered recall list for a session (without modifying anything)."""
    session = models.get_session(session_id)
    if not session:
        return jsonify({"error": "Session introuvable"}), 404
    ordered = models.get_ordered_recall_list(session["work_type"], session_id)
    return jsonify(ordered)


# ---------------------------------------------------------------------------
# Twilio webhooks
# ---------------------------------------------------------------------------

@bp.post("/webhooks/sms")
def webhook_sms():
    """Inbound SMS from Twilio."""
    from_number = request.form.get("From", "")
    body = request.form.get("Body", "")
    logger.info("SMS entrant de %s: %s", from_number, body)

    # Find the attempt_id embedded in the message or look up by phone
    attempt_id = _extract_attempt_id_from_sms(body, from_number)
    if attempt_id:
        response_type = twilio_service.parse_sms_response(body)
        if response_type:
            engine.handle_sms_response(attempt_id, response_type)

    # Always return empty TwiML (no auto-reply)
    from twilio.twiml.messaging_response import MessagingResponse
    return str(MessagingResponse()), 200, {"Content-Type": "text/xml"}


@bp.post("/webhooks/call-response/<int:attempt_id>")
def webhook_call_response(attempt_id):
    """TwiML served when Twilio connects the call."""
    attempt = models.get_attempt(attempt_id)
    session = models.get_session(attempt["session_id"]) if attempt else None

    if not attempt or not session:
        from twilio.twiml.voice_response import VoiceResponse
        r = VoiceResponse()
        r.say("Une erreur s'est produite. Au revoir.", language="fr-CA")
        return str(r), 200, {"Content-Type": "text/xml"}

    retry = request.args.get("retry") == "1"
    twiml = twilio_service.twiml_ivr_menu(
        attempt_id=attempt_id,
        employee_name=attempt["employee_name"],
        work_type=session["work_type"],
        scheduled_date=session["scheduled_date"],
    )
    if retry:
        engine.handle_no_answer(attempt_id)
    return twiml, 200, {"Content-Type": "text/xml"}


@bp.post("/webhooks/call-digit/<int:attempt_id>")
def webhook_call_digit(attempt_id):
    """Twilio POSTs here with the DTMF digit pressed."""
    digit = request.form.get("Digits", "")
    logger.info("Chiffre reçu pour attempt %d: %s", attempt_id, digit)

    attempt = models.get_attempt(attempt_id)
    session = models.get_session(attempt["session_id"]) if attempt else None

    if digit == "3" and session and session.get("supervisor_phone"):
        engine.handle_call_digit(attempt_id, "3")
        twiml = twilio_service.twiml_transfer_to_supervisor(session["supervisor_phone"])
    elif digit == "1":
        engine.handle_call_digit(attempt_id, "1")
        twiml = twilio_service.twiml_accepted()
    elif digit == "2":
        engine.handle_call_digit(attempt_id, "2")
        twiml = twilio_service.twiml_refused()
    else:
        engine.handle_no_answer(attempt_id)
        twiml = twilio_service.twiml_no_input()

    return twiml, 200, {"Content-Type": "text/xml"}


@bp.post("/webhooks/call-status/<int:attempt_id>")
def webhook_call_status(attempt_id):
    """Twilio call status callback (no-answer, busy, failed, etc.)."""
    call_status = request.form.get("CallStatus", "")
    logger.info("Status appel pour attempt %d: %s", attempt_id, call_status)
    engine.handle_call_status(attempt_id, call_status)
    return "", 204


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_attempt_id_from_sms(body: str, from_number: str) -> int | None:
    """
    Extract attempt_id from the SMS body (format: "... (Réf: #42)")
    or fall back to looking up the most recent active attempt by phone number.
    """
    import re
    match = re.search(r"#(\d+)", body)
    if match:
        return int(match.group(1))

    # Fallback: find the latest pending/sms_sent attempt for this phone
    with models.get_db() as conn:
        row = conn.execute(
            """SELECT a.id FROM recall_attempts a
               JOIN employees e ON a.employee_id = e.id
               WHERE e.phone = ? AND a.status IN ('pending','sms_sent')
               ORDER BY a.created_at DESC LIMIT 1""",
            (from_number,),
        ).fetchone()
        return row["id"] if row else None
