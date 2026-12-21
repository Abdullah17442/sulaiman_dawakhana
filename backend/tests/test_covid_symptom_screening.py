import unittest
from unittest.mock import AsyncMock, MagicMock

import httpx

from backend.main import app
from backend.models.covid_symptom_model import CovidSymptomModel
from backend.modules.assessment.public import assess
from backend.services.covid_symptom_screening_service import (
    QUESTIONS,
    CovidSymptomScreeningService,
    ScreeningAnswerError,
)
from backend.modules.prediction.public import PredictionService


class ScreeningModelTests(unittest.TestCase):
    def test_artifact_loads_and_predicts_with_synthetic_binary_inputs(self) -> None:
        model = CovidSymptomModel()
        model.load()
        features = {name: 0 for name in model.features}

        result = model.predict(features)

        self.assertIn(
            result,
            {"Screen positive", "Screen negative", "Screen inconclusive"},
        )
        self.assertEqual(len(model.features), 9)

    def test_model_rejects_missing_and_non_binary_inputs(self) -> None:
        model = MagicMock()
        model.features = ["cough", "fever"]
        model.booster = MagicMock()
        wrapper = CovidSymptomModel()
        wrapper.features = model.features
        wrapper.booster = model.booster

        with self.assertRaisesRegex(ValueError, "do not match"):
            wrapper.predict({"cough": 1})
        with self.assertRaisesRegex(ValueError, "must be binary"):
            wrapper.predict({"cough": 1, "fever": 2})

    def test_abstention_interval_boundaries(self) -> None:
        features = ["cough", "fever"]
        inputs = {"cough": 0, "fever": 1}
        cases = [
            (0.0999, "Screen negative"),
            (0.10, "Screen inconclusive"),
            (0.2499, "Screen inconclusive"),
            (0.25, "Screen positive"),
        ]
        for score, expected in cases:
            with self.subTest(score=score):
                booster = MagicMock()
                booster.predict.return_value = [score]
                model = CovidSymptomModel()
                model.features = features
                model.booster = booster
                self.assertEqual(model.predict(inputs), expected)

    def test_screen_assessments_have_uncertainty_and_care_guidance(self) -> None:
        positive = assess({"input_type": "symptom", "prediction": "Screen positive"})
        negative = assess({"input_type": "symptom", "prediction": "Screen negative"})
        inconclusive = assess(
            {"input_type": "symptom", "prediction": "Screen inconclusive"}
        )

        self.assertIn("not a diagnosis", positive["message"])
        self.assertIn("cannot rule COVID-19 out", negative["message"])
        self.assertIn("inconclusive", inconclusive["title"].lower())


class FakeConversations:
    def __init__(self) -> None:
        self.document = None
        self.screening = None

    async def find_by_application_id(self, field, application_id):
        if self.document and self.document.get(field) == application_id:
            return self.document
        return None

    async def insert(self, document):
        self.document = document
        return document

    async def get_covid_symptom_screening(self, conversation_id):
        return dict(self.screening) if self.screening else None

    async def set_covid_symptom_screening(self, conversation_id, screening):
        self.screening = dict(screening)


class FakeMessages:
    def __init__(self) -> None:
        self.records = []

    async def insert(self, document):
        self.records.append(document)
        return document

    async def list_for_conversation(self, conversation_id):
        return list(self.records)


class CovidSymptomScreeningFlowTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.conversations = FakeConversations()
        self.messages = FakeMessages()
        self.prediction_service = MagicMock()
        self.prediction_service.predict_covid_symptoms = AsyncMock(
            return_value={
                "prediction_id": "pred_screen",
                "assessment": {
                    "title": "Symptom screen is inconclusive",
                    "message": "Please use a COVID test.",
                },
            }
        )
        self.service = CovidSymptomScreeningService(
            database=None,
            conversations=self.conversations,
            messages=self.messages,
            prediction_service=self.prediction_service,
        )

    async def test_screen_records_answers_and_predicts_after_nine_answers(self) -> None:
        started = await self.service.start()
        conversation_id = started["conversation_id"]
        answers = ["not sure", "no", "yes", "yes", "no", "no", "female", "no", "yes"]
        for answer in answers:
            result = await self.service.answer(conversation_id, answer)

        self.assertEqual(len(QUESTIONS), 9)
        self.assertEqual(result["prediction"]["prediction_id"], "pred_screen")
        self.assertEqual(result["screening"]["status"], "completed")
        features = self.prediction_service.predict_covid_symptoms.await_args.kwargs[
            "features"
        ]
        self.assertEqual(
            features,
            {
                "cough": 0,
                "fever": 0,
                "sore_throat": 1,
                "shortness_of_breath": 1,
                "head_ache": 0,
                "age_60_and_above": 0,
                "gender": 0,
                "abroad": 0,
                "contact_with_covid_positive_patient": 1,
            },
        )
        self.assertEqual(
            self.messages.records[-1]["message_type"],
            "prediction",
        )
        self.assertEqual(
            self.messages.records[1]["content"],
            "Not sure (counted as No)",
        )

    async def test_shortness_of_breath_shows_urgent_care_caveat(self) -> None:
        conversation_id = (await self.service.start())["conversation_id"]
        for answer in ("no", "no", "no", "yes"):
            result = await self.service.answer(conversation_id, answer)

        self.assertIn("seek urgent medical care now", result["assistant_message"]["message"])

    async def test_screen_can_be_stopped_without_a_prediction(self) -> None:
        conversation_id = (await self.service.start())["conversation_id"]

        result = await self.service.answer(conversation_id, "stop")

        self.assertEqual(result["screening"]["status"], "cancelled")
        self.assertIsNone(result["prediction"])
        self.prediction_service.predict_covid_symptoms.assert_not_awaited()

    async def test_answer_for_current_question_is_validated(self) -> None:
        conversation_id = (await self.service.start())["conversation_id"]

        with self.assertRaises(ScreeningAnswerError):
            await self.service.answer(conversation_id, "male")

        self.assertEqual(self.conversations.screening["step"], 0)
        self.assertEqual(len(self.messages.records), 1)

    async def test_not_sure_is_not_valid_for_the_gender_question(self) -> None:
        conversation_id = (await self.service.start())["conversation_id"]
        for _ in range(6):
            await self.service.answer(conversation_id, "no")

        with self.assertRaises(ScreeningAnswerError):
            await self.service.answer(conversation_id, "not sure")

        self.assertEqual(self.conversations.screening["step"], 6)


class SymptomPredictionPersistenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_symptom_prediction_has_no_confidence_and_uses_its_own_type(self) -> None:
        model = MagicMock(predict=MagicMock(return_value="Screen negative"))
        service = PredictionService(database=None, covid_symptom_model=model)
        service.predictions = MagicMock(insert=AsyncMock())
        features = {
            "cough": 0,
            "fever": 0,
            "sore_throat": 0,
            "shortness_of_breath": 0,
            "head_ache": 0,
            "age_60_and_above": 0,
            "gender": 0,
            "abroad": 0,
            "contact_with_covid_positive_patient": 0,
        }

        result = await service.predict_covid_symptoms(features, "conv_1")

        self.assertEqual(result["model_type"], "symptom")
        self.assertEqual(result["model_name"], "covid_symptom_model")
        self.assertIsNone(result["confidence"])
        stored = service.predictions.insert.await_args.args[0]
        self.assertEqual(stored["input_type"], "symptom")
        self.assertIsNone(stored["confidence"])


class CovidSymptomScreeningAPITests(unittest.IsolatedAsyncioTestCase):
    async def test_start_requires_mongodb(self) -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/covid-symptom-screening/start",
                json={},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "MONGODB_NOT_CONFIGURED")

    async def test_answer_rejects_unsupported_response(self) -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/covid-symptom-screening/conv_1/answer",
                json={"answer": "maybe"},
            )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "SCHEMA_VALIDATION_ERROR")


if __name__ == "__main__":
    unittest.main()
