"""
Configuration — loads and validates all settings from environment variables.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Literal

NotificationChannel = Literal["call", "whatsapp", "both"]


@dataclass
class Config:
    # ── LeetCode ─────────────────────────────────────────────────────────────
    leetcode_username: str
    leetcode_timezone: str  # e.g. "Asia/Kolkata" — used to determine "today"

    # ── Twilio ────────────────────────────────────────────────────────────────
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_from_number: str   # E.164 format, e.g. +12015551234
    to_phone_number: str      # E.164 format — your personal number

    # ── Notification channel ──────────────────────────────────────────────────
    notification_channel: NotificationChannel  # "call" | "whatsapp" | "both"

    # ── Message content ───────────────────────────────────────────────────────
    reminder_message: str
    error_alert_message: str

    # ── Schedule ──────────────────────────────────────────────────────────────
    # List of "HH:MM" strings in UTC — job only fires if current time matches
    reminder_times: list[str] = field(default_factory=lambda: ["21:00", "23:00", "23:30"])

    # ── Behaviour flags ───────────────────────────────────────────────────────
    notify_on_error: bool = True

    # ── Derived (set automatically) ───────────────────────────────────────────
    twilio_whatsapp_from: str = field(init=False)

    def __post_init__(self) -> None:
        self.twilio_whatsapp_from = f"whatsapp:{self.twilio_from_number}"

    # ─────────────────────────────────────────────────────────────────────────

    @classmethod
    def from_env(cls) -> "Config":
        """Load config from environment variables, raising ValueError on missing required vars."""
        errors: list[str] = []

        def require(key: str) -> str:
            value = os.getenv(key, "").strip()
            if not value:
                errors.append(f"Missing required env var: {key}")
            return value

        def optional(key: str, default: str = "") -> str:
            return os.getenv(key, default).strip() or default

        leetcode_username    = require("LEETCODE_USERNAME")
        leetcode_timezone    = optional("LEETCODE_TIMEZONE", "UTC")
        twilio_account_sid   = require("TWILIO_ACCOUNT_SID")
        twilio_auth_token    = require("TWILIO_AUTH_TOKEN")
        twilio_from_number   = require("TWILIO_FROM_NUMBER")
        to_phone_number      = require("TO_PHONE_NUMBER")

        raw_channel = optional("NOTIFICATION_CHANNEL", "call").lower()
        if raw_channel not in ("call", "whatsapp", "both"):
            errors.append(
                f"NOTIFICATION_CHANNEL must be 'call', 'whatsapp', or 'both'. Got: '{raw_channel}'"
            )
        notification_channel: NotificationChannel = raw_channel  # type: ignore[assignment]

        reminder_message = optional(
            "REMINDER_MESSAGE",
            "Hey! You haven't solved a LeetCode problem today. "
            "Don't break your streak! Open LeetCode now and keep that green dot alive.",
        )
        error_alert_message = optional(
            "ERROR_ALERT_MESSAGE",
            "LeetCode Streak Reminder encountered an error and could not verify your submissions. "
            "Please check your streak manually.",
        )
        notify_on_error = optional("NOTIFY_ON_ERROR", "true").lower() in ("true", "1", "yes")

        # Parse REMINDER_TIMES — comma-separated "HH:MM" values in UTC
        # e.g. "21:00,23:00,23:30"  (defaults to 9pm, 11pm, 11:30pm GMT)
        raw_times = optional("REMINDER_TIMES", "21:00,23:00,23:30")
        reminder_times: list[str] = []
        for t in raw_times.split(","):
            t = t.strip()
            try:
                hour, minute = t.split(":")
                if not (0 <= int(hour) <= 23 and 0 <= int(minute) <= 59):
                    raise ValueError()
                reminder_times.append(f"{int(hour):02d}:{int(minute):02d}")
            except ValueError:
                errors.append(
                    f"REMINDER_TIMES contains invalid time '{t}'. "
                    f"Use comma-separated HH:MM values in UTC, e.g. '21:00,23:00,23:30'."
                )

        if errors:
            raise ValueError("\n".join(errors))

        return cls(
            leetcode_username=leetcode_username,
            leetcode_timezone=leetcode_timezone,
            twilio_account_sid=twilio_account_sid,
            twilio_auth_token=twilio_auth_token,
            twilio_from_number=twilio_from_number,
            to_phone_number=to_phone_number,
            notification_channel=notification_channel,
            reminder_message=reminder_message,
            error_alert_message=error_alert_message,
            notify_on_error=notify_on_error,
            reminder_times=reminder_times,
        )