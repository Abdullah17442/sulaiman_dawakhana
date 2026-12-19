"""Checks the AI's reply before the user sees it."""

from .reply_checks import (
    DIAGNOSIS_REPLY,
    INVENTED_RESULT_REPLY,
    MEDICATION_REPLY,
    PHONE_NUMBER_NOTE,
    check_reply,
    claims_a_result,
    gives_a_diagnosis,
    gives_medicine_dose,
)

__all__ = [
    "DIAGNOSIS_REPLY",
    "INVENTED_RESULT_REPLY",
    "MEDICATION_REPLY",
    "PHONE_NUMBER_NOTE",
    "check_reply",
    "claims_a_result",
    "gives_a_diagnosis",
    "gives_medicine_dose",
]
