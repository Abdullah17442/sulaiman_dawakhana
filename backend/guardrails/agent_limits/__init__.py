"""Caps on the agent's tool and model calls, and the CONFIRM gate."""

from .limits import (
    ALLOWED_TOOL_NAMES,
    CONFIRMATION_MARKER,
    MAX_LLM_CALLS,
    MAX_PREDICTIONS_PER_REQUEST,
    MAX_TOOL_CALLS,
    RECENT_MESSAGE_LIMIT,
    is_confirmation_message,
    summary_shown_since_last_result,
)

__all__ = [
    "ALLOWED_TOOL_NAMES",
    "CONFIRMATION_MARKER",
    "MAX_LLM_CALLS",
    "MAX_PREDICTIONS_PER_REQUEST",
    "MAX_TOOL_CALLS",
    "RECENT_MESSAGE_LIMIT",
    "is_confirmation_message",
    "summary_shown_since_last_result",
]
