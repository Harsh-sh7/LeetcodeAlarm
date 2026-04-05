"""
Notifier — sends reminders via Twilio voice call and/or WhatsApp message.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException

from config import Config

logger = logging.getLogger(__name__)


def _build_twiml(message: str) -> str:
    """Build a TwiML <Response> that reads `message` aloud twice with a pause."""
    response = ET.Element("Response")

    # First reading
    say1 = ET.SubElement(response, "Say", voice="Polly.Joanna", language="en-US")
    say1.text = message

    # Short pause so the listener can register the first reading
    ET.SubElement(response, "Pause", length="1")

    # Repeat once for clarity
    say2 = ET.SubElement(response, "Say", voice="Polly.Joanna", language="en-US")
    say2.text = message

    return '<?xml version="1.0" encoding="UTF-8"?>' + ET.tostring(response, encoding="unicode")


class Notifier:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.client = Client(config.twilio_account_sid, config.twilio_auth_token)

    # ── Public interface ──────────────────────────────────────────────────────

    def send_reminder(self) -> None:
        """Send the streak reminder via the configured channel(s)."""
        self._dispatch(self.config.reminder_message)

    def send_error_alert(self, error_detail: str) -> None:
        """Send a best-effort error alert (channel errors are logged, not re-raised)."""
        message = f"{self.config.error_alert_message} Detail: {error_detail}"
        try:
            self._dispatch(message)
        except Exception as e:
            logger.warning("Error alert delivery also failed: %s", e)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _dispatch(self, message: str) -> None:
        channel = self.config.notification_channel
        errors: list[str] = []

        if channel in ("call", "both"):
            try:
                self._make_call(message)
            except Exception as e:
                errors.append(f"Voice call failed: {e}")
                logger.error("Voice call error: %s", e)

        if channel in ("whatsapp", "both"):
            try:
                self._send_whatsapp(message)
            except Exception as e:
                errors.append(f"WhatsApp message failed: {e}")
                logger.error("WhatsApp error: %s", e)

        if errors and len(errors) == (2 if channel == "both" else 1):
            # All configured channels failed
            raise RuntimeError("; ".join(errors))

    def _make_call(self, message: str) -> None:
        twiml = _build_twiml(message)
        logger.info("Initiating voice call to %s…", self.config.to_phone_number)

        try:
            call = self.client.calls.create(
                twiml=twiml,
                to=self.config.to_phone_number,
                from_=self.config.twilio_from_number,
            )
            logger.info("Call initiated. SID: %s", call.sid)
        except TwilioRestException as e:
            raise RuntimeError(f"Twilio call error (code {e.code}): {e.msg}") from e

    def _send_whatsapp(self, message: str) -> None:
        to_whatsapp = f"whatsapp:{self.config.to_phone_number}"
        logger.info("Sending WhatsApp message to %s…", self.config.to_phone_number)

        try:
            msg = self.client.messages.create(
                body=message,
                from_=self.config.twilio_whatsapp_from,
                to=to_whatsapp,
            )
            logger.info("WhatsApp message sent. SID: %s", msg.sid)
        except TwilioRestException as e:
            raise RuntimeError(f"Twilio WhatsApp error (code {e.code}): {e.msg}") from e