"""
Core recall engine — orchestrates the sequence:
  create session → send SMS → escalate to call → record response → advance list
"""

import logging
from datetime import datetime, timezone

from recall import models, twilio_service, scheduler

logger = logging.getLogger(__name__)


def start_recall_session(session_id: int):
    """
    Kick off a recall session by contacting the first eligible employee.
    """
    session = models.get_session(session_id)
    if not session:
        raise ValueError(f"Session {session_id} introuvable.")
    if session["status"] not in ("pending",):
        raise ValueError(f"Session {session_id} déjà démarrée (status={session['status']}).")

    models.update_session_status(session_id, "in_progress")
    _contact_next(session_id)


def _contact_next(session_id: int):
    session = models.get_session(session_id)
    if not session:
        return

    ordered = models.get_ordered_recall_list(session["work_type"], session_id)
    if not ordered:
        logger.info("Session %s: liste épuisée — aucun employé disponible.", session_id)
        models.update_session_status(session_id, "exhausted")
        return

    next_employee = ordered[0]
    position = len(models.get_attempts_for_session(session_id)) + 1
    attempt_id = models.create_attempt(session_id, next_employee["id"], position)

    logger.info(
        "Session %s: contacter %s (pos=%d, attempt=%d)",
        session_id, next_employee["name"], position, attempt_id,
    )

    _send_sms(attempt_id, session)


def _send_sms(attempt_id: int, session: dict):
    attempt = models.get_attempt(attempt_id)
    if not attempt:
        return

    try:
        sid = twilio_service.send_sms(
            to_phone=attempt["employee_phone"],
            employee_name=attempt["employee_name"],
            work_type=session["work_type"],
            scheduled_date=session["scheduled_date"],
            attempt_id=attempt_id,
        )
        models.update_attempt(
            attempt_id,
            status="sms_sent",
            sms_sent_at=datetime.now(timezone.utc).isoformat(),
            twilio_sms_sid=sid,
        )
        scheduler.schedule_sms_timeout(attempt_id, session["sms_timeout_min"])
    except Exception as exc:
        logger.error("Erreur envoi SMS (attempt %d): %s", attempt_id, exc)
        # Skip directly to call
        escalate_to_call(attempt_id)


def escalate_to_call(attempt_id: int):
    """Called by the scheduler when the SMS timeout expires with no reply."""
    attempt = models.get_attempt(attempt_id)
    if not attempt or attempt["status"] not in ("pending", "sms_sent"):
        return  # already resolved

    session = models.get_session(attempt["session_id"])
    if not session:
        return

    try:
        sid = twilio_service.initiate_call(
            to_phone=attempt["employee_phone"],
            attempt_id=attempt_id,
        )
        models.update_attempt(
            attempt_id,
            status="call_sent",
            call_sent_at=datetime.now(timezone.utc).isoformat(),
            twilio_call_sid=sid,
        )
        scheduler.schedule_call_timeout(attempt_id, session["call_timeout_sec"])
    except Exception as exc:
        logger.error("Erreur appel (attempt %d): %s", attempt_id, exc)
        handle_no_answer(attempt_id)


def handle_sms_response(attempt_id: int, response: str):
    """
    Process an inbound SMS response ('accepted', 'refused', 'transferred').
    """
    attempt = models.get_attempt(attempt_id)
    if not attempt or attempt["status"] not in ("pending", "sms_sent"):
        return

    scheduler.cancel_sms_timeout(attempt_id)
    _apply_response(attempt_id, response)


def handle_call_digit(attempt_id: int, digit: str):
    """Process a DTMF digit pressed during the voice call."""
    scheduler.cancel_call_timeout(attempt_id)
    mapping = {"1": "accepted", "2": "refused", "3": "transferred"}
    response = mapping.get(digit, "no_answer")
    _apply_response(attempt_id, response)


def handle_no_answer(attempt_id: int):
    """Called when the voice call went unanswered."""
    attempt = models.get_attempt(attempt_id)
    if not attempt or attempt["status"] not in ("call_sent",):
        return
    _apply_response(attempt_id, "no_answer")


def handle_call_status(attempt_id: int, call_status: str):
    """
    Twilio call status callback — catches busy/failed/no-answer events
    directly from Twilio before our timeout job fires.
    """
    if call_status in ("busy", "failed", "no-answer"):
        scheduler.cancel_call_timeout(attempt_id)
        handle_no_answer(attempt_id)


def _apply_response(attempt_id: int, response: str):
    attempt = models.get_attempt(attempt_id)
    if not attempt:
        return

    models.update_attempt(
        attempt_id,
        status=response,
        responded_at=datetime.now(timezone.utc).isoformat(),
    )

    session = models.get_session(attempt["session_id"])
    if not session:
        return

    if response == "accepted":
        models.record_recall_history(
            attempt["employee_id"], attempt["session_id"], session["work_type"]
        )
        models.update_session_status(attempt["session_id"], "filled")
        logger.info(
            "Session %s remplie par %s.",
            attempt["session_id"], attempt["employee_name"],
        )
    elif response == "transferred":
        # The voice call TwiML handles the actual transfer;
        # we still record the outcome and mark the session as filled
        # (supervisor will coordinate directly).
        models.record_recall_history(
            attempt["employee_id"], attempt["session_id"], session["work_type"]
        )
        models.update_session_status(attempt["session_id"], "filled")
        logger.info(
            "Session %s: transfert au contremaître demandé par %s.",
            attempt["session_id"], attempt["employee_name"],
        )
    else:
        # refused or no_answer → advance to next employee
        logger.info(
            "Session %s: %s de %s — passage au suivant.",
            attempt["session_id"], response, attempt["employee_name"],
        )
        _contact_next(attempt["session_id"])
