"""Runs the conversation flow for the nine-input COVID symptom screener."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from backend.core.database.repositories import ConversationRepository, MessageRepository
from backend.modules.prediction.public import PredictionService

QUESTIONS = (
    {
        "field": "cough",
        "type": "yes_no",
        "text": "In the last 10 days, have you had a cough?",
    },
    {
        "field": "fever",
        "type": "yes_no",
        "text": "In the last 10 days, have you had a fever?",
    },
    {
        "field": "sore_throat",
        "type": "yes_no",
        "text": "In the last 10 days, have you had a sore throat?",
    },
    {
        "field": "shortness_of_breath",
        "type": "yes_no",
        "text": "In the last 10 days, have you had shortness of breath?",
    },
    {
        "field": "head_ache",
        "type": "yes_no",
        "text": "In the last 10 days, have you had a headache?",
    },
    {
        "field": "age_60_and_above",
        "type": "yes_no",
        "text": "Are you 60 years old or older?",
    },
    {
        "field": "gender",
        "type": "gender",
        "text": "The research model only supports male/female categories. Which should it use?",
    },
    {
        "field": "abroad",
        "type": "yes_no",
        "text": "Was a recent trip abroad the reason you sought a COVID test?",
    },
    {
        "field": "contact_with_covid_positive_patient",
        "type": "yes_no",
        "text": "Was close contact with someone who tested positive the reason you sought a COVID test?",
    },
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def public_screening_state(state: dict[str, Any] | None) -> dict[str, Any]:
    if not state:
        return {
            "active": False,
            "status": None,
            "answer_type": None,
            "question_index": None,
        }
    active = state.get("status") == "in_progress"
    step = state.get("step")
    answer_type = (
        QUESTIONS[step]["type"]
        if active and isinstance(step, int) and 0 <= step < len(QUESTIONS)
        else None
    )
    return {
        "active": active,
        "status": state.get("status"),
        "answer_type": answer_type,
        "question_index": step if active else None,
    }


class ScreeningStateError(Exception):
    """Raised when an answer is submitted for a screen that is not active."""


class ScreeningConversationNotFoundError(Exception):
    """Raised when a requested conversation does not exist."""


class ScreeningAnswerError(Exception):
    """Raised when an answer is not valid for the current question."""


class CovidSymptomScreeningService:
    def __init__(
        self,
        database: Any,
        *,
        conversations: ConversationRepository | None = None,
        messages: MessageRepository | None = None,
        prediction_service: PredictionService | None = None,
    ) -> None:
        self.conversations = (
            conversations
            if conversations is not None
            else ConversationRepository(database)
        )
        self.messages = messages if messages is not None else MessageRepository(database)
        self.prediction_service = (
            prediction_service
            if prediction_service is not None
            else PredictionService(database)
        )

    async def _ensure_conversation(self, conversation_id: str | None) -> str:
        conversation_id = conversation_id or f"conv_{uuid4().hex}"
        existing = await self.conversations.find_by_application_id(
            "conversation_id", conversation_id
        )
        if existing is None:
            now = _now()
            await self.conversations.insert(
                {
                    "conversation_id": conversation_id,
                    "created_at": now,
                    "updated_at": now,
                }
            )
        return conversation_id

    async def _insert_message(
        self,
        conversation_id: str,
        role: str,
        message: str,
        *,
        message_type: str = "text",
        prediction_id: str | None = None,
    ) -> dict[str, Any]:
        record = {
            "message_id": f"msg_{uuid4().hex}",
            "conversation_id": conversation_id,
            "role": role,
            "content": message,
            "message_type": message_type,
            "prediction_id": prediction_id,
            "created_at": _now(),
        }
        await self.messages.insert(record)
        return {
            "message_id": record["message_id"],
            "role": role,
            "message": message,
            "created_at": record["created_at"],
        }

    async def start(self, conversation_id: str | None = None) -> dict[str, Any]:
        if conversation_id:
            conversation = await self.conversations.find_by_application_id(
                "conversation_id", conversation_id
            )
            if conversation is None:
                raise ScreeningConversationNotFoundError()
        conversation_id = await self._ensure_conversation(conversation_id)
        existing = await self.conversations.get_covid_symptom_screening(
            conversation_id
        )
        if existing and existing.get("status") == "in_progress":
            records = await self.messages.list_for_conversation(conversation_id)
            last_assistant = next(
                (record for record in reversed(records) if record.get("role") == "assistant"),
                None,
            )
            step = existing.get("step")
            current_question = (
                QUESTIONS[step]["text"]
                if isinstance(step, int) and 0 <= step < len(QUESTIONS)
                else None
            )
            if (
                last_assistant
                and current_question
                and last_assistant["content"].endswith(current_question)
            ):
                message = {
                    "message_id": last_assistant["message_id"],
                    "role": "assistant",
                    "message": last_assistant["content"],
                    "created_at": last_assistant["created_at"],
                }
                return {
                    "conversation_id": conversation_id,
                    "assistant_message": message,
                    "screening": public_screening_state(existing),
                }
            if current_question:
                assistant_message = await self._insert_message(
                    conversation_id, "assistant", current_question
                )
                return {
                    "conversation_id": conversation_id,
                    "assistant_message": assistant_message,
                    "screening": public_screening_state(existing),
                }

        state = {"status": "in_progress", "step": 0, "answers": {}}
        await self.conversations.set_covid_symptom_screening(
            conversation_id, state
        )
        first_message = (
            "I can run a short COVID symptom screen. It is not a diagnosis and it can "
            "miss cases. I will ask nine questions. You can stop at any time.\n\n"
            f"{QUESTIONS[0]['text']}"
        )
        assistant_message = await self._insert_message(
            conversation_id, "assistant", first_message
        )
        return {
            "conversation_id": conversation_id,
            "assistant_message": assistant_message,
            "screening": public_screening_state(state),
        }

    async def answer(self, conversation_id: str, answer: str) -> dict[str, Any]:
        conversation = await self.conversations.find_by_application_id(
            "conversation_id", conversation_id
        )
        if conversation is None:
            raise ScreeningConversationNotFoundError()
        state = await self.conversations.get_covid_symptom_screening(
            conversation_id
        )
        if not state or state.get("status") != "in_progress":
            raise ScreeningStateError("There is no active COVID symptom screen.")
        step = state.get("step")
        if not isinstance(step, int) or not 0 <= step < len(QUESTIONS):
            raise ScreeningStateError("The COVID symptom screen state is invalid.")

        if answer == "stop":
            state["status"] = "cancelled"
            await self.conversations.set_covid_symptom_screening(
                conversation_id, state
            )
            user_message = await self._insert_message(
                conversation_id, "user", "Stop screening"
            )
            assistant_message = await self._insert_message(
                conversation_id,
                "assistant",
                "The screen is stopped. No result was created. You can start again any time.",
            )
            return {
                "conversation_id": conversation_id,
                "user_message": user_message,
                "assistant_message": assistant_message,
                "screening": public_screening_state(state),
                "prediction": None,
            }

        question = QUESTIONS[step]
        allowed = (
            {"male", "female"}
            if question["type"] == "gender"
            else {"yes", "no", "not sure"}
        )
        if answer not in allowed:
            raise ScreeningAnswerError(
                "Choose one of the answers shown for this question."
            )

        value = int(answer == "yes") if question["type"] == "yes_no" else int(answer == "male")
        answers = {**state.get("answers", {}), question["field"]: value}
        next_step = step + 1
        user_message = await self._insert_message(
            conversation_id,
            "user",
            "Not sure (counted as No)" if answer == "not sure" else answer.capitalize(),
        )
        state.update({"answers": answers, "step": next_step})

        if next_step < len(QUESTIONS):
            await self.conversations.set_covid_symptom_screening(
                conversation_id, state
            )
            next_question = QUESTIONS[next_step]["text"]
            if question["field"] == "shortness_of_breath" and value:
                next_question = (
                    "If your shortness of breath is severe or worsening, seek urgent "
                    f"medical care now.\n\n{next_question}"
                )
            assistant_message = await self._insert_message(
                conversation_id, "assistant", next_question
            )
            return {
                "conversation_id": conversation_id,
                "user_message": user_message,
                "assistant_message": assistant_message,
                "screening": public_screening_state(state),
                "prediction": None,
            }

        if set(answers) != {question["field"] for question in QUESTIONS}:
            raise ScreeningStateError("The COVID symptom screen is missing an answer.")
        features = {
            question["field"]: answers[question["field"]]
            for question in QUESTIONS
        }

        prediction = await self.prediction_service.predict_covid_symptoms(
            features=features,
            conversation_id=conversation_id,
        )
        state["status"] = "completed"
        await self.conversations.set_covid_symptom_screening(
            conversation_id, state
        )
        assessment = prediction["assessment"]
        assistant_message = await self._insert_message(
            conversation_id,
            "assistant",
            f"{assessment['title']}. {assessment['message']}",
            message_type="prediction",
            prediction_id=prediction["prediction_id"],
        )
        return {
            "conversation_id": conversation_id,
            "user_message": user_message,
            "assistant_message": assistant_message,
            "screening": public_screening_state(state),
            "prediction": prediction,
        }

    async def get_state(self, conversation_id: str) -> dict[str, Any]:
        state = await self.conversations.get_covid_symptom_screening(
            conversation_id
        )
        return public_screening_state(state)
