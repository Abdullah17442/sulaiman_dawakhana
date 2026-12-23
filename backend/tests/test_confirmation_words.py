import unittest

from backend.guardrails.agent_limits import is_confirmation_message


class ConfirmationWordsTest(unittest.TestCase):
    def test_confirm_in_any_case_and_with_missing_values_counts(self):
        for message in [
            "CONFIRM", "confirm", "Confirm.", "yes confirm", "Yes, CONFIRM!", "ok confirm",
            "Confirmed", "CONFIRM WITHOUT MPV", "confirm without mpv and rdw%",
        ]:
            with self.subTest(message=message):
                self.assertTrue(is_confirmation_message(message))

    def test_other_messages_do_not_count(self):
        for message in [
            "do not confirm", "I don't confirm yet", "confirm? what does that mean",
            "change age to 30 and confirm", "I do not have MPV",
        ]:
            with self.subTest(message=message):
                self.assertFalse(is_confirmation_message(message))


if __name__ == "__main__":
    unittest.main()
