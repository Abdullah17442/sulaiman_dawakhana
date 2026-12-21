from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from backend.core.http.errors import api_error
from backend.core.database.repositories import ConversationRepository
from backend.services.covid_symptom_screening_service import (
    CovidSymptomScreeningService,
    ScreeningAnswerError,
    ScreeningConversationNotFoundError,
    ScreeningStateError,
)

router = APIRouter(
    prefix="/covid-symptom-screening",
    tags=["COVID symptom screening"],
)


class StartScreeningRequest(BaseModel):
    conversation_id: str | None = None


class AnswerScreeningRequest(BaseModel):
    answer: Literal["yes", "no", "not sure", "male", "female", "stop"]


def _service(
    request: Request,
) -> tuple[Any | None, CovidSymptomScreeningService | None]:
    database = getattr(request.app.state, "mongodb_database", None)
    if database is None:
        return None, None
    return database, CovidSymptomScreeningService(database)


@router.post("/start")
async def start_screening(body: StartScreeningRequest, request: Request):
    database, service = _service(request)
    if database is None or service is None:
        return api_error(
            503,
            "MONGODB_NOT_CONFIGURED",
            "Screening is unavailable because MONGODB_URI is not configured.",
        )
    try:
        result = await service.start(body.conversation_id)
    except ScreeningConversationNotFoundError:
        return api_error(404, "NOT_FOUND", "Conversation not found.")
    return {"data": result}


@router.get("/{conversation_id}")
async def get_screening_state(conversation_id: str, request: Request):
    database, service = _service(request)
    if database is None or service is None:
        return api_error(
            503,
            "MONGODB_NOT_CONFIGURED",
            "Screening is unavailable because MONGODB_URI is not configured.",
        )
    conversation = await ConversationRepository(database).find_by_application_id(
        "conversation_id", conversation_id
    )
    if conversation is None:
        return api_error(404, "NOT_FOUND", "Conversation not found.")
    return {"data": await service.get_state(conversation_id)}


@router.post("/{conversation_id}/answer")
async def answer_screening(
    conversation_id: str,
    body: AnswerScreeningRequest,
    request: Request,
):
    database, service = _service(request)
    if database is None or service is None:
        return api_error(
            503,
            "MONGODB_NOT_CONFIGURED",
            "Screening is unavailable because MONGODB_URI is not configured.",
        )
    try:
        result = await service.answer(conversation_id, body.answer)
    except ScreeningConversationNotFoundError:
        return api_error(404, "NOT_FOUND", "Conversation not found.")
    except ScreeningStateError as exc:
        return api_error(409, "SCREENING_NOT_ACTIVE", str(exc))
    except ScreeningAnswerError as exc:
        return api_error(422, "INVALID_SCREENING_ANSWER", str(exc))
    except (FileNotFoundError, ValueError) as exc:
        return api_error(503, "AI_SERVICE_UNAVAILABLE", str(exc))
    return {"data": result}
