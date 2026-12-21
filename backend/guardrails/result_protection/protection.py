"""Keeps recorded model results from being changed or overstated.

The model's own label and confidence are never changed. Below the confidence
band where the app may say "this looks like COVID-19", the AI is only shown
the plain-language assessment, so it cannot tell someone they have COVID-19.
The confidence bands themselves live in services/assessment.py.
"""

from typing import Any

from backend.modules.assessment.public import assess, is_covid_result


def explainable_result(prediction: dict[str, Any]) -> dict[str, str | None]:
    """The result as the AI may see it."""
    assessment = assess(prediction)
    if is_covid_result(prediction) and assessment["level"] != "covid":
        return {"prediction": assessment["title"], "guidance": assessment["message"]}
    return {"prediction": prediction.get("prediction"), "guidance": prediction.get("guidance")}


def authoritative_result_line(prediction: dict[str, Any]) -> str:
    """The result written by code, added to the agent's reply word for word."""
    assessment = assess(prediction)
    if is_covid_result(prediction) and assessment["level"] != "covid":
        return f"{assessment['title']}. {assessment['message']}"
    return (
        f"Recorded model result: {prediction['prediction']}; "
        f"confidence: {prediction.get('confidence')}; "
        f"guidance: {prediction['guidance']}"
    )
