"""How sure the model must be before the app tells someone it looks like COVID-19."""

import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.modules.assessment.public import (
    FOLLOW_UP_QUESTIONS,
    assess,
    parse_answer,
    record_answer,
)
from backend.services.chat_service import ChatService
from backend.modules.prediction.public import PredictionService


def prediction(confidence, label="Covid", **extra):
    return {
        "prediction_id": "pred_1",
        "conversation_id": "conv_1",
        "input_type": "image",
        "prediction": label,
        "confidence": confidence,
        "guidance": "Stored guidance.",
        **extra,
    }


def answer_all(**answers):
    follow_up = None
    for question in FOLLOW_UP_QUESTIONS:
        follow_up = record_answer(follow_up, question.id, answers.get(question.id, "no"))
    return follow_up


class ConfidenceBandTests(unittest.TestCase):
    def test_each_band_of_a_covid_result_gets_its_own_next_step(self) -> None:
        cases = [
            (0.45, "unclear"), (0.50, "unclear"), (None, "unclear"),
            (0.51, "questions"), (0.699, "questions"),
            (0.70, "reports"), (0.90, "reports"),
            (0.901, "covid"), (1.0, "covid"),
        ]
        for confidence, level in cases:
            for label in ("Covid", "Positive"):
                with self.subTest(confidence=confidence, label=label):
                    self.assertEqual(assess(prediction(confidence, label))["level"], level)

    def test_only_the_top_band_says_the_result_is_covid(self) -> None:
        self.assertIn("looks like COVID-19", assess(prediction(0.95))["title"])
        for confidence in (0.4, 0.6, 0.8):
            self.assertNotIn("looks like COVID-19", json.dumps(assess(prediction(confidence))))

    def test_top_band_is_still_not_presented_as_a_confirmed_diagnosis(self) -> None:
        self.assertIn("not a confirmed diagnosis", assess(prediction(0.95))["message"])

    def test_other_results_are_not_given_covid_bands(self) -> None:
        for label in ("Normal", "Negative", "Viral_Pneumonia"):
            with self.subTest(label=label):
                self.assertEqual(assess(prediction(0.6, label))["level"], "other")

    def test_reports_band_asks_for_uploaded_or_typed_reports(self) -> None:
        message = assess(prediction(0.8))["message"]
        self.assertIn("Add test report", message)
        self.assertIn("report", message)
        self.assertIn("type", message.lower())


class FollowUpAnswerTests(unittest.TestCase):
    def test_understands_everyday_answers(self) -> None:
        cases = {
            "Yes": "yes", "yeah, since Monday": "yes", "No.": "no", "nope": "no",
            "Not sure": "unsure", "I don't know": "unsure", "no idea": "unsure",
            "What does this mean?": None, "Nothing hurts": None, "yes?": None,
            "No, actually yes I am having trouble breathing": None,
            "Yes, wait no I feel fine": None,
            "Yes, I do not have chest pain": None,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_answer(text), expected)

    def test_warning_signs_lead_straight_to_urgent_help(self) -> None:
        follow_up = record_answer(None, "warning_signs", "yes")
        self.assertEqual(assess(prediction(0.6, follow_up=follow_up))["level"], "urgent")

    def test_answers_decide_the_next_step(self) -> None:
        likely = assess(prediction(0.6, follow_up=answer_all(smell_taste="yes")))
        unlikely = assess(prediction(0.6, follow_up=answer_all()))
        self.assertEqual(likely["level"], "test_soon")
        self.assertEqual(unlikely["level"], "watch")

    def test_answers_never_turn_an_unsure_result_into_covid(self) -> None:
        everything = {q.id: "yes" for q in FOLLOW_UP_QUESTIONS if q.id != "warning_signs"}
        result = assess(prediction(0.6, follow_up=answer_all(**everything)))
        self.assertNotIn("looks like COVID-19", json.dumps(result))


class ChatFollowUpTests(unittest.IsolatedAsyncioTestCase):
    def service(self, stored):
        self.gemini = MagicMock(generate_content=AsyncMock(return_value="An explanation."))
        service = ChatService(database=MagicMock(), gemini_client=self.gemini)
        service.conversations = MagicMock(
            find_by_application_id=AsyncMock(return_value={"conversation_id": "conv_1"}),
            touch=AsyncMock(),
        )
        service.messages = MagicMock(
            list_for_conversation=AsyncMock(return_value=[]), insert=AsyncMock()
        )
        service.predictions = MagicMock(
            find_by_application_id=AsyncMock(return_value=stored), save_follow_up=AsyncMock()
        )
        return service

    async def test_an_answer_is_saved_and_the_next_question_asked(self) -> None:
        first, second = FOLLOW_UP_QUESTIONS[:2]
        service = self.service(prediction(0.6, follow_up={"asked": first.id, "answers": {}}))

        reply = await service.send_message("No", "conv_1", "pred_1")

        self.assertIn(second.text, reply["message"])
        saved = service.predictions.save_follow_up.await_args.args
        self.assertEqual(saved, ("pred_1", {"asked": second.id, "answers": {first.id: "no"}}))
        self.gemini.generate_content.assert_not_awaited()

    async def test_the_last_answer_gives_the_plain_language_outcome(self) -> None:
        last = FOLLOW_UP_QUESTIONS[-1]
        answers = {q.id: "no" for q in FOLLOW_UP_QUESTIONS[:-1]}
        service = self.service(prediction(0.6, follow_up={"asked": last.id, "answers": answers}))

        reply = await service.send_message("No", "conv_1", "pred_1")

        expected = assess(prediction(0.6, follow_up=answer_all()))
        self.assertIn(expected["message"], reply["message"])

    async def test_a_side_question_is_answered_and_the_question_repeated(self) -> None:
        first = FOLLOW_UP_QUESTIONS[0]
        service = self.service(prediction(0.6, follow_up={"asked": first.id, "answers": {}}))

        reply = await service.send_message("What does this mean?", "conv_1", "pred_1")

        self.assertIn("An explanation.", reply["message"])
        self.assertIn(first.text, reply["message"])

    async def test_gemini_is_told_what_it_may_say_about_the_result(self) -> None:
        service = self.service(prediction(0.8))

        await service.send_message("Do I have covid?", "conv_1", "pred_1")

        prompt, rules = self.gemini.generate_content.await_args.args
        self.assertEqual(json.loads(prompt)["assessment"]["level"], "reports")
        self.assertIn("only when the assessment level is 'covid'", rules)
        self.assertIn("everyday words", rules)
        self.assertIn("more reliable than this model", rules)


class AnnouncedPredictionTests(unittest.IsolatedAsyncioTestCase):
    async def predict(self, confidence):
        router = MagicMock(predict_image=MagicMock(return_value=("Covid", confidence)))
        service = PredictionService(router=router)
        service.predictions = MagicMock(insert=AsyncMock())
        service.messages = MagicMock(insert=AsyncMock())
        with patch("backend.modules.prediction.service.preprocess_image"):
            result = await service.predict_image(b"x", "image/png", "conv_1", announce=True)
        return result, service

    async def test_unsure_result_starts_the_questions_in_the_chat(self) -> None:
        result, service = await self.predict(0.6)

        message = service.messages.insert.await_args.args[0]
        stored = service.predictions.insert.await_args.args[0]
        self.assertIn(FOLLOW_UP_QUESTIONS[0].text, message["content"])
        self.assertEqual(message["message_type"], "prediction")
        self.assertEqual(message["prediction_id"], result["prediction_id"])
        self.assertEqual(stored["follow_up"]["asked"], FOLLOW_UP_QUESTIONS[0].id)
        self.assertEqual(result["assessment"]["level"], "questions")

    async def test_the_models_own_result_is_stored_unchanged(self) -> None:
        _, service = await self.predict(0.6)

        stored = service.predictions.insert.await_args.args[0]
        self.assertEqual((stored["prediction"], stored["confidence"]), ("Covid", 0.6))


if __name__ == "__main__":
    unittest.main()
