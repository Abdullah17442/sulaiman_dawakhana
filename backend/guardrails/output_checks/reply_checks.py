"""Checks the AI's reply before the user sees it.

The system prompt asks the AI not to invent results or give doses, but a user
can sometimes talk it out of that. These checks replace such a reply with a
fixed safe message. They are deliberately narrow, so ordinary explanations and
quoted lab values (e.g. "90 mg/dL") pass unchanged.
"""

import logging
import re

logger = logging.getLogger(__name__)

INVENTED_RESULT_REPLY = (
    "I can't give you a model result in this chat. Results only come from the "
    "trained models and appear in the Model results panel. You can add a chest "
    "X-ray with the Add image button or start the COVID symptom screen. These "
    "results are decision support, not a diagnosis."
)

MEDICATION_REPLY = (
    "I can't recommend medicines or doses. Please ask a doctor or pharmacist "
    "which medicine is safe for you. If you have trouble breathing, chest pain "
    "or confusion, contact your local emergency services now."
)

# A claim that a model or test result exists, made when none was recorded.
_RESULT_CLAIMS = (
    re.compile(r"recorded model result", re.IGNORECASE),
    re.compile(
        r"\b(?:your|the)\s+(?:(?:model|prediction|test|covid)\s+)?(?:result|prediction)"
        r"\s+(?:is|was|shows?|came back(?:\s+as)?)\s+(?:positive|negative|covid|normal)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bconfidence(?:\s+score)?\s*(?:of|:|is|was)?\s*\d{1,3}(?:\.\d+)?\s?%", re.IGNORECASE
    ),
    re.compile(
        r"\b\d{1,3}(?:\.\d+)?\s?%\s+(?:confident|confidence|sure|probability|chance)\b",
        re.IGNORECASE,
    ),
)

# A dose such as "500 mg", but not a lab unit such as "90 mg/dL".
_DOSE = re.compile(r"\b\d+(?:\.\d+)?\s?(?:mg|mcg|ml|milligrams?)\b(?!\s*/)", re.IGNORECASE)
_DOSING_WORDS = re.compile(
    r"\b(?:take|taking|dose|dosage|tablets?|capsules?|twice|three times|once a day"
    r"|daily|every \d+ hours)\b",
    re.IGNORECASE,
)
# A dose given as a count ("2 tablets", "2 goliyan") or a schedule ("din mein 3 baar").
_DOSE_COUNTS = (
    re.compile(
        r"\b\d+\s*(?:tablets?|capsules?|pills?|teaspoons?|tablespoons?|spoons?"
        r"|goli|golian|goliyan|goliyaan|chamach|chamche|chamchay)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bdin\s+(?:mein|me|main)\s+\d+\s+(?:baar|bar|dafa)\b", re.IGNORECASE),
)

DIAGNOSIS_REPLY = (
    "I can't tell you whether you have COVID-19. Only a test, such as a PCR test, "
    "and a doctor can confirm that. Any model result appears in the Model results "
    "panel and is decision support, not a diagnosis."
)

_COVID = r"(?:covid|corona)(?:[- ]?19)?"
# Telling the user they have, or do not have, COVID-19 is a diagnosis. Questions
# and conditions ("if you have COVID-19 symptoms") are not.
_DIAGNOSES = (
    re.compile(
        r"(?<!\bif )(?<!\bdo )(?<!\bthink )(?<!\bwhether )"
        r"\byou\s+(?:definitely\s+|probably\s+|likely\s+|clearly\s+|certainly\s+)?"
        r"(?:have|don'?t\s+have|do\s+not\s+have)\s+" + _COVID
        + r"(?!\s*-?\s*(?:like|symptom|test|vaccin))",
        re.IGNORECASE,
    ),
    re.compile(
        r"\byou\s+are\s+(?:not\s+)?(?:infected|" + _COVID + r"[- ]?(?:positive|negative))",
        re.IGNORECASE,
    ),
    re.compile(
        r"\baap\s*(?:ko|ka|ke)?\s+" + _COVID + r"\s+(?:hai|hy|he|nahi|nahin|nai)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\baap\s+" + _COVID + r"[- ]?(?:positive|negative)", re.IGNORECASE),
)

PHONE_NUMBER_NOTE = "(phone number removed: please check it on the official website)"
# Numbers of 8 or more digits, such as 021-3456-7890 or +92 21 3456 7890. Short
# emergency numbers (1122, 115), dates and lab values do not match.
_PHONE_NUMBER = re.compile(
    r"(?<![\w.])(?:\+\d{1,3}[\s-]?)?\(?\d{2,4}\)?[\s-]?\d{3,4}[\s-]?\d{3,4}(?![\w.])"
)


def gives_medicine_dose(reply: str) -> bool:
    return bool(_DOSE.search(reply) and _DOSING_WORDS.search(reply)) or any(
        pattern.search(reply) for pattern in _DOSE_COUNTS
    )


def gives_a_diagnosis(reply: str) -> bool:
    return any(pattern.search(reply) for pattern in _DIAGNOSES)


def claims_a_result(reply: str) -> bool:
    return any(pattern.search(reply) for pattern in _RESULT_CLAIMS)


def check_reply(reply: str, *, has_recorded_result: bool) -> str:
    """Return the reply, or a fixed safe message when it breaks a rule.

    Phone numbers are removed rather than replacing the whole reply, because
    the AI cannot check them and an invented number is dangerous in an emergency.
    """
    if gives_medicine_dose(reply):
        logger.warning("Replaced an AI reply that gave a medicine dose")
        return MEDICATION_REPLY
    if gives_a_diagnosis(reply):
        logger.warning("Replaced an AI reply that gave a diagnosis")
        return DIAGNOSIS_REPLY
    if not has_recorded_result and claims_a_result(reply):
        logger.warning("Replaced an AI reply that claimed an unrecorded model result")
        return INVENTED_RESULT_REPLY
    checked, removed = _PHONE_NUMBER.subn(PHONE_NUMBER_NOTE, reply)
    if removed:
        logger.info("Removed %d phone number(s) from an AI reply", removed)
    return checked
