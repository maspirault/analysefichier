"""
Core recall engine — orchestrates the recall session workflow.

Manual mode (no Twilio):
  - Supervisor creates a session
  - Uses the ordered list to know who to call
  - Records responses (O/RE/PR/TA) manually via the UI/API
  - Engine updates last_recall_date per business rules

Phone attempt flow (when Twilio is configured):
  - start_recall_session → _contact_next → send SMS → escalate to call
  - Try phone1, then phone2 if PR on phone1
"""

import logging
from datetime import datetime, timezone

from recall import models

logger = logging.getLogger(__name__)


def start_recall_session(session_id: int):
    """
    Mark session as in_progress.
    In manual mode, this just changes status so the UI shows it as active.
    """
    session = models.get_session(session_id)
    if not session:
        raise ValueError(f"Session {session_id} introuvable.")
    if session["status"] not in ("pending",):
        raise ValueError(f"Session {session_id} déjà démarrée (status={session['status']}).")

    models.update_session_status(session_id, "in_progress")
    logger.info("Session %s démarrée.", session_id)


def create_next_call_entry(session_id: int, employee_id: int, phone_used: str,
                            recours_level: int, called_by: str = None, notes: str = None) -> int:
    """
    Create a call_log entry for the next employee to contact.
    Returns the call_log entry id.
    """
    session = models.get_session(session_id)
    if not session:
        raise ValueError(f"Session {session_id} introuvable.")

    # Count existing attempts to determine attempt_order
    existing = models.get_call_log_for_session(session_id)
    attempt_order = len(existing) + 1

    call_log_id = models.create_call_log_entry(
        session_id=session_id,
        employee_id=employee_id,
        recours_level=recours_level,
        attempt_order=attempt_order,
        work_date=session["work_date"],
        ot_start_time=session["ot_start_time"],
        phone_used=phone_used,
        called_by=called_by,
        notes=notes,
    )
    logger.info(
        "Session %s: tentative #%d créée pour employé %d (tél: %s)",
        session_id, attempt_order, employee_id, phone_used,
    )
    return call_log_id


def record_response(call_log_id: int, response: str, called_by: str = None, notes: str = None):
    """
    Record a response (O/RE/PR/TA) for a call log entry.
    Updates employee.last_recall_date per business rules.

    If response == 'O': session may be marked filled.
    If response == 'PR' and employee has phone2: a new entry is created for phone2.
    """
    entry = models.get_call_log_entry(call_log_id)
    if not entry:
        raise ValueError(f"Entrée call_log {call_log_id} introuvable.")

    success = models.record_call_response(call_log_id, response, called_by, notes)
    if not success:
        raise ValueError(f"Impossible d'enregistrer la réponse pour call_log {call_log_id}.")

    session = models.get_session(entry["session_id"])
    if not session:
        return

    logger.info(
        "Session %s: réponse '%s' enregistrée pour employé %d.",
        entry["session_id"], response, entry["employee_id"],
    )

    if response == "O":
        models.update_session_status(entry["session_id"], "filled")
        logger.info("Session %s remplie.", entry["session_id"])
    # For PR/RE/TA, the session remains in_progress — move to next employee manually


def handle_pr_try_phone2(call_log_id: int, called_by: str = None) -> int | None:
    """
    When response is PR on phone1, check if employee has phone2.
    If yes, create a new call_log entry for phone2.
    Returns the new call_log_id, or None if no phone2.
    """
    entry = models.get_call_log_entry(call_log_id)
    if not entry:
        return None

    emp = models.get_employee(entry["employee_id"])
    if not emp or not emp.get("phone2"):
        return None

    # Only try phone2 if this was an attempt on phone1
    if entry.get("phone_used") == emp.get("phone2"):
        return None  # Already tried phone2

    session = models.get_session(entry["session_id"])
    if not session:
        return None

    existing = models.get_call_log_for_session(entry["session_id"])
    attempt_order = len(existing) + 1

    new_id = models.create_call_log_entry(
        session_id=entry["session_id"],
        employee_id=entry["employee_id"],
        recours_level=entry["recours_level"],
        attempt_order=attempt_order,
        work_date=session["work_date"],
        ot_start_time=session["ot_start_time"],
        phone_used=emp["phone2"],
        called_by=called_by,
        notes="Tentative sur téléphone 2",
    )
    logger.info(
        "Session %s: tentative sur tél2 (%s) pour employé %d — call_log %d",
        entry["session_id"], emp["phone2"], entry["employee_id"], new_id,
    )
    return new_id


# ---------------------------------------------------------------------------
# Optional Twilio-based automation (kept for future use)
# ---------------------------------------------------------------------------

def escalate_to_call(call_log_id: int):
    """Called when SMS timeout expires — try to initiate a voice call."""
    try:
        from recall import twilio_service, scheduler
    except ImportError:
        logger.warning("twilio_service non disponible.")
        return

    entry = models.get_call_log_entry(call_log_id)
    if not entry or entry.get("response") is not None:
        return  # Already responded

    session = models.get_session(entry["session_id"])
    if not session:
        return

    try:
        sid = twilio_service.initiate_call(
            to_phone=entry["phone_used"],
            attempt_id=call_log_id,
        )
        logger.info("Appel initié (call_log %d), SID=%s", call_log_id, sid)
    except Exception as exc:
        logger.error("Erreur appel (call_log %d): %s", call_log_id, exc)
        # Record as PR (pas de réponse)
        models.record_call_response(call_log_id, "PR", notes="Erreur appel automatique")


def handle_call_digit(call_log_id: int, digit: str, called_by: str = None):
    """Process a DTMF digit pressed during a voice call."""
    mapping = {"1": "O", "2": "RE", "9": "PR"}
    response = mapping.get(digit, "PR")
    record_response(call_log_id, response, called_by=called_by)


def handle_no_answer(call_log_id: int):
    """Called when the voice call went unanswered."""
    entry = models.get_call_log_entry(call_log_id)
    if not entry or entry.get("response") is not None:
        return
    record_response(call_log_id, "PR", notes="Pas de réponse — appel automatique")
