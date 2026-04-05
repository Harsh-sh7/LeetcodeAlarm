"""
LeetCode Checker — scrapes the public LeetCode GraphQL API to detect today's submissions.

No authentication required; uses the public recent-submissions endpoint.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests

logger = logging.getLogger(__name__)

_GRAPHQL_URL = "https://leetcode.com/graphql"
_RECENT_SUBMISSIONS_QUERY = """
query recentAcSubmissions($username: String!, $limit: Int!) {
  recentAcSubmissionList(username: $username, limit: $limit) {
    id
    title
    timestamp
  }
}
"""

_HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "leetcode-streak-reminder/1.0 (github.com/your-org/leetcode-streak-reminder)",
    "Referer": "https://leetcode.com",
}

_REQUEST_TIMEOUT = 15  # seconds
_SUBMISSION_FETCH_LIMIT = 10  # enough to cover today without fetching a huge list


class LeetCodeChecker:
    def __init__(self, username: str, timezone_str: str = "UTC") -> None:
        self.username = username
        try:
            self.tz = ZoneInfo(timezone_str)
        except ZoneInfoNotFoundError:
            logger.warning(
                "Unknown timezone '%s'. Falling back to UTC.", timezone_str
            )
            self.tz = ZoneInfo("UTC")

    # ─────────────────────────────────────────────────────────────────────────

    def solved_today(self) -> bool:
        """Return True if the user has at least one accepted submission today (in their local timezone)."""
        submissions = self._fetch_recent_accepted()
        today = datetime.now(self.tz).date()

        for sub in submissions:
            ts = int(sub["timestamp"])
            submitted_date = datetime.fromtimestamp(ts, tz=self.tz).date()
            if submitted_date == today:
                logger.info(
                    "Found accepted submission today: '%s' at %s",
                    sub["title"],
                    datetime.fromtimestamp(ts, tz=self.tz).strftime("%H:%M %Z"),
                )
                return True

        logger.info("No accepted submissions found today (%s) for user '%s'.", today, self.username)
        return False

    # ─────────────────────────────────────────────────────────────────────────

    def _fetch_recent_accepted(self) -> list[dict]:
        """Fetch recent accepted submissions from the LeetCode GraphQL API."""
        payload = {
            "query": _RECENT_SUBMISSIONS_QUERY,
            "variables": {
                "username": self.username,
                "limit": _SUBMISSION_FETCH_LIMIT,
            },
        }

        try:
            response = requests.post(
                _GRAPHQL_URL,
                json=payload,
                headers=_HEADERS,
                timeout=_REQUEST_TIMEOUT,
            )
            response.raise_for_status()
        except requests.exceptions.Timeout:
            raise RuntimeError("LeetCode API request timed out after %ds." % _REQUEST_TIMEOUT)
        except requests.exceptions.HTTPError as e:
            raise RuntimeError(f"LeetCode API returned HTTP {response.status_code}: {e}")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Network error while contacting LeetCode: {e}")

        data = response.json()

        # Surface GraphQL-level errors
        if "errors" in data:
            messages = [err.get("message", "unknown") for err in data["errors"]]
            raise RuntimeError(f"LeetCode GraphQL error(s): {'; '.join(messages)}")

        submissions: list[dict] | None = (
            data.get("data", {}).get("recentAcSubmissionList")
        )

        if submissions is None:
            raise RuntimeError(
                f"Unexpected LeetCode API response structure. "
                f"Check that the username '{self.username}' exists and has a public profile."
            )

        return submissions