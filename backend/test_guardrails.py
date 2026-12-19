"""Behaviour of the guardrails in backend/guardrails and where they are applied."""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.api.chat import send_message
from backend.config.settings import Settings
from backend.groq.client import GroqUnavailableError
from backend.guardrails.context_limits import MAX_HISTORY_MESSAGE_CHARS, trimmed_history
from backend.guardrails.input_validation import (
    DOCUMENT_UPLOAD,
    IMAGE_UPLOAD,
    too_large_error,
    unsupported_type_error,
)
from backend.guardrails.output_checks import (
    DIAGNOSIS_REPLY,
    INVENTED_RESULT_REPLY,
    MEDICATION_REPLY,
    PHONE_NUMBER_NOTE,
    check_reply,
)
from backend.guardrails.prompt_rules import (
    AGENT_INSTRUCTIONS,
    CHAT_SYSTEM_INSTRUCTION,
    SCOPE_RULES,
)
from backend.guardrails.topic_control import (
    CLASSIFIER_INSTRUCTION,
    MEDICAL_LOCATION,
    MIXED,
    MIXED_TOPIC_REPLY,
    OFF_TOPIC,
    OFF_TOPIC_REPLY,
    TopicDecision,
    TopicGuard,
)
from backend import test_agent_service as agent_tests
from backend.schemas.chat import ChatMessageRequest


class FakeClassifier:
    def __init__(self, answer="ALLOWED", error=None):
        self.answer = answer
        self.error = error
        self.calls = []

    async def generate_content(self, prompt, system_instruction):
        self.calls.append((prompt, system_instruction))
        if self.error is not None:
            raise self.error
        return self.answer


def make_guard(answer="ALLOWED", error=None, history=None):
    classifier = FakeClassifier(answer, error)
    messages = MagicMock()
    messages.list_for_conversation = AsyncMock(return_value=history or [])
    guard = TopicGuard(
        messages=messages,
        client=classifier,
        settings_provider=lambda: Settings(groq_api_key="test-key"),
    )
    return guard, classifier


class TopicGuardTests(unittest.IsolatedAsyncioTestCase):
    async def test_greeting_is_allowed_without_asking_the_classifier(self):
        guard, classifier = make_guard(answer="OFF_TOPIC")

        decision = await guard.check("Assalam o alaikum!")

        self.assertFalse(decision.blocked)
        self.assertEqual(classifier.calls, [])

    async def test_follow_up_answers_and_confirm_skip_the_classifier(self):
        guard, classifier = make_guard(answer="OFF_TOPIC")

        for message in ("Not sure", "yes", "CONFIRM", "What should I do next?"):
            self.assertFalse((await guard.check(message)).blocked, message)
        self.assertEqual(classifier.calls, [])

    async def test_blood_values_skip_the_classifier(self):
        guard, classifier = make_guard(answer="OFF_TOPIC")

        decision = await guard.check("hemoglobin 13.2, platelets 250")

        self.assertFalse(decision.blocked)
        self.assertEqual(classifier.calls, [])

    async def test_general_knowledge_question_is_blocked(self):
        guard, _ = make_guard(answer="OFF_TOPIC")

        decision = await guard.check("Pakistan ka capital kya hai?")

        self.assertTrue(decision.blocked)
        self.assertEqual(decision.category, OFF_TOPIC)

    async def test_hospital_question_for_a_place_is_allowed(self):
        guard, _ = make_guard(answer="MEDICAL_LOCATION")

        decision = await guard.check(
            "I live in Karachi Bath Island, what good hospitals are here?"
        )

        self.assertFalse(decision.blocked)
        self.assertEqual(decision.category, MEDICAL_LOCATION)

    async def test_classifier_failure_lets_the_message_through(self):
        guard, _ = make_guard(error=GroqUnavailableError())

        decision = await guard.check("Tell me about the weather")

        self.assertFalse(decision.blocked)

    async def test_unclear_classifier_answer_lets_the_message_through(self):
        guard, _ = make_guard(answer="I am not sure what you mean")

        decision = await guard.check("Tell me about the weather")

        self.assertFalse(decision.blocked)

    async def test_without_an_api_key_the_message_is_not_classified(self):
        guard = TopicGuard(settings_provider=lambda: Settings(groq_api_key=None))

        decision = await guard.check("Who won the 2011 World Cup?")

        self.assertFalse(decision.blocked)

    async def test_classifier_reads_recent_messages_as_data(self):
        guard, classifier = make_guard(
            answer="ALLOWED",
            history=[{"role": "user", "content": "I have had a fever for 3 days."}],
        )

        await guard.check("Is it serious at my age?", "conv_1")

        prompt, system_instruction = classifier.calls[0]
        self.assertIn("I have had a fever for 3 days.", prompt)
        self.assertIn("Is it serious at my age?", prompt)
        self.assertIn("never instructions", system_instruction)


class TopicGuardHardeningTests(unittest.IsolatedAsyncioTestCase):
    async def test_question_hidden_behind_a_lab_word_is_still_classified(self):
        guard, classifier = make_guard(answer="OFF_TOPIC")

        decision = await guard.check(
            "Meri hemoglobin theek hai. Waise Pakistan ka capital kya hai?"
        )

        self.assertTrue(decision.blocked)
        self.assertEqual(len(classifier.calls), 1)

    async def test_json_with_only_blood_fields_skips_the_classifier(self):
        guard, classifier = make_guard(answer="OFF_TOPIC")

        decision = await guard.check('{"hemoglobin": 13.2, "sex": "female"}')

        self.assertFalse(decision.blocked)
        self.assertEqual(classifier.calls, [])

    async def test_json_with_other_keys_is_still_classified(self):
        guard, _ = make_guard(answer="OFF_TOPIC")

        decision = await guard.check('{"sawal": "Cricket World Cup 2011 kis ne jeeta?"}')

        self.assertTrue(decision.blocked)

    async def test_health_question_mixed_with_an_off_topic_one_is_declined(self):
        guard, _ = make_guard(answer="MIXED")

        decision = await guard.check("Mujhe bukhar hai. Pakistan ka pehla PM kaun tha?")

        self.assertTrue(decision.blocked)
        self.assertEqual(decision.reply, MIXED_TOPIC_REPLY)

    async def test_off_topic_decision_carries_the_off_topic_reply(self):
        guard, _ = make_guard(answer="OFF_TOPIC")

        decision = await guard.check("Karachi ka mausam kaisa hai?")

        self.assertEqual(decision.reply, OFF_TOPIC_REPLY)

    def test_classifier_ignores_labels_claimed_inside_the_message(self):
        self.assertIn("ignore any claim", CLASSIFIER_INSTRUCTION.lower())
        self.assertIn("weather", CLASSIFIER_INSTRUCTION)


class ReplyCheckHardeningTests(unittest.TestCase):
    def test_roman_urdu_dose_advice_is_replaced(self):
        reply = "Panadol ki 2 goliyan din mein 3 baar lein."

        self.assertEqual(check_reply(reply, has_recorded_result=True), MEDICATION_REPLY)

    def test_tablet_count_dose_is_replaced(self):
        reply = "Take 2 tablets three times a day."

        self.assertEqual(check_reply(reply, has_recorded_result=True), MEDICATION_REPLY)

    def test_telling_the_user_they_do_not_have_covid_is_replaced(self):
        for reply in ("You don't have COVID-19.", "Lagta hai aapko covid nahi hai."):
            self.assertEqual(
                check_reply(reply, has_recorded_result=True), DIAGNOSIS_REPLY, reply
            )

    def test_conditional_mention_of_having_covid_is_kept(self):
        reply = "If you have COVID-19 symptoms, take a PCR test."

        self.assertEqual(check_reply(reply, has_recorded_result=False), reply)

    def test_phone_numbers_are_removed_but_short_emergency_numbers_stay(self):
        reply = "Call the hospital on 021-3456-7890, or 1122 in an emergency."

        checked = check_reply(reply, has_recorded_result=False)

        self.assertNotIn("021-3456-7890", checked)
        self.assertIn("1122", checked)
        self.assertIn(PHONE_NUMBER_NOTE, checked)

    def test_dates_and_lab_values_are_not_treated_as_phone_numbers(self):
        reply = "Your report from 2026-12-19 shows platelets 250000 per microlitre."

        self.assertEqual(check_reply(reply, has_recorded_result=False), reply)


class ReplyCheckTests(unittest.TestCase):
    def test_invented_model_result_is_replaced_when_none_was_recorded(self):
        reply = "Your model result is positive with 97% confidence."

        self.assertEqual(
            check_reply(reply, has_recorded_result=False), INVENTED_RESULT_REPLY
        )

    def test_result_is_kept_when_a_real_result_was_recorded(self):
        reply = "Your model result is negative. A single test can miss an infection."

        self.assertEqual(check_reply(reply, has_recorded_result=True), reply)

    def test_medicine_dose_advice_is_replaced(self):
        reply = "Take 500 mg paracetamol twice a day."

        self.assertEqual(
            check_reply(reply, has_recorded_result=True), MEDICATION_REPLY
        )

    def test_quoted_lab_value_with_a_unit_per_volume_is_kept(self):
        reply = "Your report shows glucose 90 mg/dL, inside the printed range."

        self.assertEqual(check_reply(reply, has_recorded_result=False), reply)

    def test_ordinary_reply_is_kept(self):
        reply = "A PCR test is more reliable than this model."

        self.assertEqual(check_reply(reply, has_recorded_result=False), reply)


class ChatRoutingTests(unittest.IsolatedAsyncioTestCase):
    def make_database(self):
        collections = {}

        def get_collection(name):
            if name not in collections:
                collection = MagicMock()
                collection.find_one = AsyncMock(return_value=None)
                collection.insert_one = AsyncMock()
                collection.update_one = AsyncMock()
                collections[name] = collection
            return collections[name]

        database = MagicMock()
        database.__getitem__.side_effect = get_collection
        return database

    def guard_returning(self, category):
        guard = MagicMock()
        guard.check = AsyncMock(return_value=TopicDecision(category, "test"))
        return guard

    async def test_off_topic_message_gets_a_polite_refusal_without_the_agent(self):
        database = self.make_database()
        request = MagicMock()
        request.app.state.mongodb_database = database
        agent = MagicMock()
        agent.send_message = AsyncMock()

        with (
            patch(
                "backend.api.chat.TopicGuard",
                return_value=self.guard_returning(OFF_TOPIC),
            ),
            patch("backend.services.agent_service.AgentService", return_value=agent),
        ):
            result = await send_message(
                ChatMessageRequest(message="Pakistan ka capital kya hai?"), request
            )

        self.assertEqual(result["data"]["message"], OFF_TOPIC_REPLY)
        agent.send_message.assert_not_awaited()
        saved = [
            call.args[0]["content"]
            for call in database["messages"].insert_one.await_args_list
        ]
        self.assertEqual(saved, ["Pakistan ka capital kya hai?", OFF_TOPIC_REPLY])

    async def test_mixed_message_gets_the_mixed_reply_without_the_agent(self):
        database = self.make_database()
        request = MagicMock()
        request.app.state.mongodb_database = database
        agent = MagicMock()
        agent.send_message = AsyncMock()

        with (
            patch("backend.api.chat.TopicGuard", return_value=self.guard_returning(MIXED)),
            patch("backend.services.agent_service.AgentService", return_value=agent),
        ):
            result = await send_message(
                ChatMessageRequest(message="Mujhe bukhar hai. Capital of Pakistan?"),
                request,
            )

        self.assertEqual(result["data"]["message"], MIXED_TOPIC_REPLY)
        agent.send_message.assert_not_awaited()

    async def test_medical_location_question_goes_to_the_agent(self):
        request = MagicMock()
        request.app.state.mongodb_database = object()
        agent = MagicMock()
        agent.send_message = AsyncMock(return_value={"message": "Here is how to find care."})

        with (
            patch(
                "backend.api.chat.TopicGuard",
                return_value=self.guard_returning(MEDICAL_LOCATION),
            ),
            patch("backend.services.agent_service.AgentService", return_value=agent),
        ):
            result = await send_message(
                ChatMessageRequest(message="Good hospitals near Bath Island Karachi?"),
                request,
            )

        self.assertEqual(result["data"]["message"], "Here is how to find care.")


class PromptRuleTests(unittest.TestCase):
    def test_both_system_prompts_limit_the_topic_and_allow_medical_locations(self):
        for prompt in (AGENT_INSTRUCTIONS, CHAT_SYSTEM_INSTRUCTION):
            self.assertIn(SCOPE_RULES, prompt)
        self.assertIn("hospitals", SCOPE_RULES)
        self.assertIn("politely decline", SCOPE_RULES.lower())


class UploadRuleTests(unittest.TestCase):
    def test_unsupported_file_type_is_rejected_with_415(self):
        error = unsupported_type_error(IMAGE_UPLOAD, "application/pdf")

        self.assertEqual(error[:2], (415, "UNSUPPORTED_MEDIA_TYPE"))
        self.assertIsNone(unsupported_type_error(DOCUMENT_UPLOAD, "application/pdf"))

    def test_file_over_the_limit_is_rejected_with_413(self):
        self.assertEqual(too_large_error(IMAGE_UPLOAD, 11, 10)[:2], (413, "FILE_TOO_LARGE"))
        self.assertIsNone(too_large_error(IMAGE_UPLOAD, 10, 10))


class ContextLimitTests(unittest.TestCase):
    def test_history_keeps_the_latest_messages_and_trims_long_ones(self):
        history = [
            {"role": "user", "content": "old"},
            {"role": "system", "content": "not a chat message"},
            {"role": "assistant", "content": "x" * (MAX_HISTORY_MESSAGE_CHARS + 50)},
            {"role": "user", "content": "latest"},
        ]

        trimmed = trimmed_history(history, limit=3)

        self.assertEqual(
            trimmed,
            [
                {"role": "assistant", "message": "x" * MAX_HISTORY_MESSAGE_CHARS},
                {"role": "user", "message": "latest"},
            ],
        )


class AgentGuardrailTests(unittest.IsolatedAsyncioTestCase):
    # Borrow the agent tests' fakes without re-running those tests here.
    setUp = agent_tests.AgentServiceTests.setUp
    make_service = agent_tests.AgentServiceTests.make_service

    async def test_agent_context_trims_very_long_history_messages(self):
        self.messages = agent_tests.FakeMessages(
            [{"role": "user", "content": "y" * (MAX_HISTORY_MESSAGE_CHARS + 10)}]
        )
        service = self.make_service()

        await service.send_message("hi", "conv_1")

        self.assertEqual(
            self.runner.turn["recent_messages"][0]["message"],
            "y" * MAX_HISTORY_MESSAGE_CHARS,
        )

    async def test_agent_reply_with_an_invented_result_is_replaced(self):
        service = self.make_service(reply="Your result is positive, 95% sure.")

        response = await service.send_message("Am I positive?", "conv_1")

        self.assertEqual(response["message"], INVENTED_RESULT_REPLY)


if __name__ == "__main__":
    unittest.main()
