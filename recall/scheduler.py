"""
Background scheduler that drives the SMS → call escalation and
auto-advance to the next employee on the recall list.

Uses APScheduler's BackgroundScheduler (in-process, thread-based).
Jobs are stored in memory — a server restart clears pending escalations
(they will be re-queued on the next API heartbeat if needed).
"""

import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="America/Toronto")


def start():
    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler démarré.")


def stop():
    if scheduler.running:
        scheduler.shutdown(wait=False)


def schedule_sms_timeout(attempt_id: int, timeout_minutes: int):
    """
    Schedule a job that will escalate from SMS to voice call
    after `timeout_minutes` of no response.
    """
    from recall.engine import escalate_to_call  # avoid circular import

    run_at = datetime.now(timezone.utc) + timedelta(minutes=timeout_minutes)
    job_id = f"sms_timeout_{attempt_id}"
    scheduler.add_job(
        escalate_to_call,
        "date",
        run_date=run_at,
        args=[attempt_id],
        id=job_id,
        replace_existing=True,
    )
    logger.info("Job SMS timeout planifié: %s à %s", job_id, run_at.isoformat())


def cancel_sms_timeout(attempt_id: int):
    job_id = f"sms_timeout_{attempt_id}"
    try:
        scheduler.remove_job(job_id)
        logger.info("Job annulé: %s", job_id)
    except Exception:
        pass


def schedule_call_timeout(attempt_id: int, timeout_seconds: int):
    """
    Schedule a job to mark the attempt as no-answer and advance to the
    next employee if the call goes unanswered.
    """
    from recall.engine import handle_no_answer  # avoid circular import

    run_at = datetime.now(timezone.utc) + timedelta(seconds=timeout_seconds + 10)
    job_id = f"call_timeout_{attempt_id}"
    scheduler.add_job(
        handle_no_answer,
        "date",
        run_date=run_at,
        args=[attempt_id],
        id=job_id,
        replace_existing=True,
    )
    logger.info("Job call timeout planifié: %s à %s", job_id, run_at.isoformat())


def cancel_call_timeout(attempt_id: int):
    job_id = f"call_timeout_{attempt_id}"
    try:
        scheduler.remove_job(job_id)
    except Exception:
        pass
