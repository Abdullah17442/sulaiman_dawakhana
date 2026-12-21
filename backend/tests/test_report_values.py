"""Values copied from a lab report reach the model complete and in its units."""

import unittest

from backend.guardrails.prompt_rules import AGENT_INSTRUCTIONS
from backend.models.agent_tools import AgentToolContext, create_agent_tools
from backend.modules.prediction.schemas import TextPredictionRequest
from backend.shared.preprocessing.text_preprocessing import (
    TEXT_FEATURE_NAMES,
    preprocess_text,
)
from backend.tests.test_agent_service import FakeConversations, FakeTool

# As printed on a report that has no absolute counts and no MPV.
REPORT = {
    "sex": "male", "age": 23, "leukocytes": 3600, "neutrophilsP": 42,
    "lymphocytesP": 44, "monocytesP": 6, "eosinophilsP": 8, "basophilsP": 0,
    "redbloodcells": 5.40, "mcv": 84, "mch": 28, "mchc": 33, "rdwP": 12,
    "hemoglobin": 15.2, "hematocritP": 46, "platelets": 112000,
}
COUNTS = {
    "neutrophils": 1512, "lymphocytes": 1584, "monocytes": 216,
    "eosinophils": 288, "basophils": 0,
}


class SaveReportValuesTests(unittest.IsolatedAsyncioTestCase):
    async def save(self, values, stored=None):
        self.conversations = FakeConversations(stored)
        context = AgentToolContext(
            conversation_id="conv_1",
            conversations=self.conversations,
            predictions=None,
            prediction_service=None,
            initial_confirmation_status=None,
            confirmation_summary_shown_at_start=False,
            current_values=dict(stored or {}),
        )
        save = create_agent_tools(context, function_tool_factory=FakeTool)[0]
        return await save.function(values=values)

    async def test_only_mpv_is_missing_from_a_report_without_absolute_counts(self):
        result = await self.save(REPORT)

        self.assertEqual(result["rejected_fields"], {})
        self.assertEqual(result["still_missing_fields"], ["mpv"])
        self.assertEqual(result["calculated_fields"], COUNTS)

    async def test_a_printed_absolute_count_is_kept(self):
        result = await self.save({**REPORT, "neutrophils": 1490})

        self.assertEqual(self.conversations.values["neutrophils"], 1490)
        self.assertNotIn("neutrophils", result["calculated_fields"])

    async def test_counts_are_calculated_from_values_saved_earlier(self):
        await self.save({"mpv": 10}, stored=REPORT)

        self.assertEqual(self.conversations.values["lymphocytes"], 1584)

    async def test_correcting_the_wbc_updates_calculated_counts_only(self):
        await self.save(
            {"leukocytes": 5000}, stored={**REPORT, **COUNTS, "neutrophils": 1490}
        )

        self.assertEqual(self.conversations.values["lymphocytes"], 2200)
        self.assertEqual(self.conversations.values["neutrophils"], 1490)

    async def test_nothing_is_calculated_without_the_wbc(self):
        result = await self.save({"neutrophilsP": 42})

        self.assertEqual(result["calculated_fields"], {})
        self.assertIn("neutrophils", result["still_missing_fields"])


class ModelUnitTests(unittest.TestCase):
    """Trained on white cells per uL, and red cells and platelets in thousands per uL."""

    EXPECTED = {**COUNTS, "leukocytes": 3600, "redbloodcells": 5400, "platelets": 112}

    def assert_model_units(self, **printed):
        result = preprocess_text(**{**REPORT, **COUNTS, "mpv": 10, **printed})
        self.assertEqual(list(result), TEXT_FEATURE_NAMES)
        for name, value in self.EXPECTED.items():
            self.assertAlmostEqual(result[name], value, msg=name)

    def test_counts_printed_per_cubic_millimetre(self):
        self.assert_model_units()

    def test_counts_printed_in_thousands(self):
        self.assert_model_units(
            leukocytes=3.6, neutrophils=1.512, lymphocytes=1.584, monocytes=0.216,
            eosinophils=0.288, basophils=0, platelets=112,
        )

    def test_red_cells_printed_as_a_full_count(self):
        self.assert_model_units(redbloodcells=5_400_000)

    def test_values_already_in_model_units_are_unchanged(self):
        self.assert_model_units(redbloodcells=5400, platelets=112)

    def test_api_accepts_counts_as_printed(self):
        request = TextPredictionRequest(
            **{**REPORT, **COUNTS, "mpv": 10, "redbloodcells": 5_400_000}
        )
        self.assertEqual(request.leukocytes, 3600)


class AgentInstructionTests(unittest.TestCase):
    def test_agent_is_told_not_to_ask_for_counts_it_can_calculate(self):
        self.assertIn("calculates the five absolute counts", AGENT_INSTRUCTIONS)


if __name__ == "__main__":
    unittest.main()
