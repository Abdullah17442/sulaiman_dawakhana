"""Caps on what the AI agent may do in one request, and the CONFIRM gate.

The agent may only run a prediction after the user has seen a summary of the
collected values in an earlier message and replied CONFIRM.
"""

import re
from typing import Any

MAX_LLM_CALLS = 6
MAX_TOOL_CALLS = 8
MAX_PREDICTIONS_PER_REQUEST = 1
RECENT_MESSAGE_LIMIT = 10
ALLOWED_TOOL_NAMES = frozenset(
    {"save_collected_values", "confirm_values", "predict_text", "get_prediction"}
)
CONFIRMATION_MARKER = (
    "Please reply CONFIRM to approve these values before I run the prediction."
)

# Any letter case, e.g. "confirm", "Yes, confirm", "Confirmed" or "CONFIRM without MPV".
_CONFIRMATION = re.compile(
    r"\s*(?:(?:yes|ok|okay|i)[,\s]+)?confirm(?:ed)?"
    r"(?:\s+without\s+[a-z0-9%\s,]+)?[.!\s]*",
    re.IGNORECASE,
)


def is_confirmation_message(message: str) -> bool:
    return bool(_CONFIRMATION.fullmatch(message))


def summary_shown_since_last_result(history: list[dict[str, Any]]) -> bool:
    """True when the values summary was shown after the latest model result."""
    for item in reversed(history):
        if item.get("role") != "assistant" or not isinstance(item.get("content"), str):
            continue
        if (
            item.get("message_type") == "prediction"
            or item.get("prediction_id") is not None
            or "Recorded model result:" in item["content"]
        ):
            return False
        if CONFIRMATION_MARKER in item["content"]:
            return True
    return False
