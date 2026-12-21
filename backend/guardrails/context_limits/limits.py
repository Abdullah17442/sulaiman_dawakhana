"""Limits on what goes into a prompt.

They keep one long report or message from crowding everything else out, and
keep only real chat turns, so stored text cannot pose as a system message.
"""

from typing import Any

MAX_REPORTS = 3
MAX_REPORT_CHARS = 20_000
MAX_HISTORY_MESSAGE_CHARS = 4_000
CHAT_ROLES = frozenset({"user", "assistant"})


def readable_reports(saved: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The newest uploaded reports that have text, trimmed for the prompt."""
    return [
        {
            "filename": item["filename"],
            "text": item["extracted_text"][:MAX_REPORT_CHARS],
        }
        for item in saved
        if item.get("extracted_text")
    ][-MAX_REPORTS:]


def trimmed_history(history: list[dict[str, Any]], limit: int) -> list[dict[str, str]]:
    """The last `limit` stored messages, as user/assistant turns of bounded length."""
    return [
        {"role": item["role"], "message": item["content"][:MAX_HISTORY_MESSAGE_CHARS]}
        for item in history[-limit:]
        if item.get("role") in CHAT_ROLES and isinstance(item.get("content"), str)
    ]
