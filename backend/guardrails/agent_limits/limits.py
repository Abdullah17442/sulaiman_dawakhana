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

# Any letter case and wording: "confirm", "Confirm please", "I confirm these values",
# "CONFIRM WITHOUT MPV", "go ahead", or "I do not have MPV" (run without it).
_CONFIRM_WORDS = re.compile(
    r"\b(?:confirm(?:ed|s)?|go\s+ahead|proceed|run\s+(?:it|the\s+(?:model|prediction))"
    r"|skip\s+(?:it|them))\b",
    re.IGNORECASE,
)
_NO_VALUE = re.compile(
    r"\b(?:(?:do\s+not|don'?t|dont)\s+have|not\s+available|unavailable|n/a)\b",
    re.IGNORECASE,
)
_NEGATION = re.compile(
    r"\b(?:not|no|never|don'?t|dont|cancel|wait|stop)\b", re.IGNORECASE
)


def is_confirmation_message(message: str) -> bool:
    """True when the user approves running the model on the values shown.

    A question, or a message with a number (a new or changed value), never
    counts. Saying a value is not available counts: the model runs without it.
    """
    text = message.strip()
    if not text or "?" in text or re.search(r"\d", text):
        return False
    if _NO_VALUE.search(text):
        return True
    if _NEGATION.search(text):
        return False
    return bool(_CONFIRM_WORDS.search(text))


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
