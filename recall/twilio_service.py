"""
Twilio integration for SMS and voice calls.

Flow per employee:
  1. Send SMS → wait sms_timeout_min minutes
  2. If no reply → initiate voice call with IVR
  3. Employee presses 1 (accept), 2 (refuse), or 3 (transfer to supervisor)
  4. Webhook updates the attempt status → scheduler moves to next employee if refused/no-answer
"""

import os
import logging
from datetime import datetime

from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather
from twilio.twiml.messaging_response import MessagingResponse

logger = logging.getLogger(__name__)

ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
FROM_NUMBER = os.environ.get("TWILIO_FROM_NUMBER", "")
APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:5001")

_client = None


def _get_client():
    global _client
    if _client is None:
        if not ACCOUNT_SID or not AUTH_TOKEN:
            raise RuntimeError(
                "Variables d'environnement TWILIO_ACCOUNT_SID et TWILIO_AUTH_TOKEN requises."
            )
        _client = Client(ACCOUNT_SID, AUTH_TOKEN)
    return _client


# ---------------------------------------------------------------------------
# SMS
# ---------------------------------------------------------------------------

def send_sms(to_phone: str, employee_name: str, work_type: str,
             scheduled_date: str, attempt_id: int) -> str:
    """Send the initial recall SMS. Returns the Twilio message SID."""
    body = (
        f"Bonjour {employee_name},\n"
        f"Vous êtes appelé en temps supplémentaire ({work_type}) "
        f"le {scheduled_date}.\n"
        f"Répondez :\n"
        f"  OUI – pour accepter\n"
        f"  NON – pour refuser\n"
        f"  CHEF – pour parler au contremaître\n"
        f"(Réf: #{attempt_id})"
    )
    client = _get_client()
    message = client.messages.create(
        body=body,
        from_=FROM_NUMBER,
        to=to_phone,
    )
    logger.info("SMS envoyé à %s, SID=%s", to_phone, message.sid)
    return message.sid


# ---------------------------------------------------------------------------
# Voice call
# ---------------------------------------------------------------------------

def initiate_call(to_phone: str, attempt_id: int) -> str:
    """Initiate a voice call with IVR. Returns the Twilio call SID."""
    action_url = f"{APP_BASE_URL}/recall/webhooks/call-response/{attempt_id}"
    status_url = f"{APP_BASE_URL}/recall/webhooks/call-status/{attempt_id}"

    client = _get_client()
    call = client.calls.create(
        to=to_phone,
        from_=FROM_NUMBER,
        url=action_url,
        status_callback=status_url,
        status_callback_event=["completed", "no-answer", "busy", "failed"],
        timeout=60,
    )
    logger.info("Appel initié vers %s, SID=%s", to_phone, call.sid)
    return call.sid


# ---------------------------------------------------------------------------
# TwiML generators (used by webhook routes)
# ---------------------------------------------------------------------------

def twiml_ivr_menu(attempt_id: int, employee_name: str, work_type: str,
                   scheduled_date: str) -> str:
    """Generate the TwiML for the IVR menu presented during a voice call."""
    response = VoiceResponse()
    gather = Gather(
        num_digits=1,
        action=f"{APP_BASE_URL}/recall/webhooks/call-digit/{attempt_id}",
        method="POST",
        timeout=10,
    )
    gather.say(
        f"Bonjour {employee_name}. "
        f"Vous êtes appelé en temps supplémentaire pour {work_type}, "
        f"le {scheduled_date}. "
        "Appuyez sur 1 pour accepter, "
        "appuyez sur 2 pour refuser, "
        "ou appuyez sur 3 pour parler au contremaître de garde.",
        language="fr-CA",
    )
    response.append(gather)
    # Repeat once if no digit pressed
    response.redirect(
        f"{APP_BASE_URL}/recall/webhooks/call-response/{attempt_id}?retry=1"
    )
    return str(response)


def twiml_transfer_to_supervisor(supervisor_phone: str) -> str:
    """TwiML to transfer the call to the on-duty supervisor."""
    response = VoiceResponse()
    response.say(
        "Nous vous transférons maintenant au contremaître de garde. Un instant.",
        language="fr-CA",
    )
    response.dial(supervisor_phone)
    return str(response)


def twiml_accepted() -> str:
    response = VoiceResponse()
    response.say(
        "Votre acceptation a été enregistrée. Merci et bonne journée.",
        language="fr-CA",
    )
    response.hangup()
    return str(response)


def twiml_refused() -> str:
    response = VoiceResponse()
    response.say(
        "Votre refus a été enregistré. Merci.",
        language="fr-CA",
    )
    response.hangup()
    return str(response)


def twiml_no_input() -> str:
    response = VoiceResponse()
    response.say(
        "Nous n'avons pas reçu de réponse. Votre dossier sera traité comme sans réponse.",
        language="fr-CA",
    )
    response.hangup()
    return str(response)


# ---------------------------------------------------------------------------
# SMS keyword parser
# ---------------------------------------------------------------------------

_ACCEPT_KEYWORDS = {"oui", "yes", "ok", "accepte", "accept", "1"}
_REFUSE_KEYWORDS = {"non", "no", "refuse", "refus", "2"}
_TRANSFER_KEYWORDS = {"chef", "contremaître", "superviseur", "3"}


def parse_sms_response(body: str) -> str | None:
    """
    Parse an inbound SMS body.
    Returns 'accepted', 'refused', 'transferred', or None (unrecognized).
    """
    normalized = body.strip().lower()
    if normalized in _ACCEPT_KEYWORDS:
        return "accepted"
    if normalized in _REFUSE_KEYWORDS:
        return "refused"
    if normalized in _TRANSFER_KEYWORDS:
        return "transferred"
    return None
