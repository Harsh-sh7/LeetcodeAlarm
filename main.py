#!/usr/bin/env python3
"""
LeetCode Streak Reminder — Main Orchestrator
Checks if the user solved a LeetCode problem today and sends a reminder if not.
"""

import sys
import logging
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

from config import Config
from leetcode import LeetCodeChecker
from notifier import Notifier

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# How many minutes either side of the scheduled time we still consider "on time".
# GitHub Actions can be late by ~1-2 minutes, so 5 min is a safe window.
_TIME_WINDOW_MINUTES = 5


def main() -> int:
    """
    Returns:
        0 — solved today (or not a scheduled time) — no reminder sent
        1 — not solved today — reminder sent successfully
        2 — error occurred
    """
    now_utc = datetime.now(timezone.utc)
    logger.info("=== LeetCode Streak Reminder ===")
    logger.info("Running at %s UTC", now_utc.strftime("%Y-%m-%d %H:%M"))

    try:
        config = Config.from_env()
    except ValueError as e:
        logger.error("Configuration error: %s", e)
        return 2

    # ── 0. Time gate ─────────────────────────────────────────────────────────
    # Cron jobs are static YAML, so we do a soft time-check here.
    # If REMINDER_TIMES is set, only proceed if current UTC time is within
    # ±TIME_WINDOW_MINUTES of one of the configured times.
    # This allows a single "run every 30 min" cron to serve any schedule,
    # OR the default 3-cron setup with custom times via env var.
    # if not _is_near_reminder_time(now_utc, config.reminder_times):
    #     logger.info(
    #         "Current time %s UTC is not within %d min of any REMINDER_TIMES %s. Skipping.",
    #         now_utc.strftime("%H:%M"),
    #         _TIME_WINDOW_MINUTES,
    #         config.reminder_times,
    #     )
    #     return 0

    # ── 1. Check LeetCode ────────────────────────────────────────────────────
    checker = LeetCodeChecker(config.leetcode_username, config.leetcode_timezone)
    try:
        solved_today = checker.solved_today()
    except Exception as e:
        logger.error("Failed to check LeetCode submissions: %s", e)
        if config.notify_on_error:
            _send_error_notification(config, str(e))
        return 2

    if solved_today:
        logger.info(
            "✅ '%s' already solved a problem today. No reminder needed.",
            config.leetcode_username,
        )
        return 0

    logger.info(
        "⚠️  No submission found today for '%s'. Sending reminder…",
        config.leetcode_username,
    )

    # ── 2. Send notification ─────────────────────────────────────────────────
    notifier = Notifier(config)
    try:
        notifier.send_reminder()
        logger.info("✅ Reminder sent successfully via %s.", config.notification_channel)
    except Exception as e:
        logger.error("Failed to send reminder: %s", e)
        return 2

    return 1


def _is_near_reminder_time(now: datetime, reminder_times: list[str]) -> bool:
    """Return True if `now` is within ±_TIME_WINDOW_MINUTES of any reminder time."""
    from datetime import timedelta

    now_minutes = now.hour * 60 + now.minute

    for t in reminder_times:
        hour, minute = map(int, t.split(":"))
        target_minutes = hour * 60 + minute
        diff = abs(now_minutes - target_minutes)
        # Wrap around midnight (e.g. 23:58 vs 00:02)
        diff = min(diff, 1440 - diff)
        if diff <= _TIME_WINDOW_MINUTES:
            return True

    return False


def _send_error_notification(config: "Config", error_message: str) -> None:
    """Best-effort error notification — failures here are silently swallowed."""
    try:
        notifier = Notifier(config)
        notifier.send_error_alert(error_message)
    except Exception as e:
        logger.warning("Could not send error notification: %s", e)


if __name__ == "__main__":
    sys.exit(main())