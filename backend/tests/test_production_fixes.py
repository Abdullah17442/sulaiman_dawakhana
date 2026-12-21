"""Fixes for the production problems: agent tools, model loading, OCR, X-ray safety."""

import asyncio
import io
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from PIL import Image, ImageDraw

from backend import main
from backend.tests import test_agent_service as agent_tests
from backend.core.settings import Settings
from backend.shared.llm.gemini_client import GeminiClientError
from backend.shared.llm.groq_client import GroqClient, GroqUnavailableError
from backend.guardrails.input_validation import NOT_XRAY_MESSAGE, XrayCheck
from backend.modules.prediction.ml.model_router import AIModelRouter
from backend.modules.prediction.ml.text_model import TextPredictionModel
from backend.modules.assessment.public import assess
from backend.services.document_extraction_service import DocumentExtractionService
from backend.modules.prediction.public import PredictionService


def png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def colourful_image() -> Image.Image:
    image = Image.new("RGB", (64, 64))
    draw = ImageDraw.Draw(image)
    for i, colour in enumerate(["red", "lime", "blue", "yellow"]):
        draw.rectangle([i * 16, 0, i * 16 + 15, 63], fill=colour)
    return image


def grey_image() -> Image.Image:
    image = Image.new("RGB", (64, 64), (40, 40, 40))
    ImageDraw.Draw(image).ellipse([10, 10, 54, 54], fill=(200, 200, 200))
    return image


# --- 3. Models are loaded once and run off the event loop -------------------


class ModelLoadingTests(unittest.IsolatedAsyncioTestCase):
    def test_routers_share_one_loaded_copy_of_each_model(self):
        first, second = AIModelRouter(), AIModelRouter()

        self.assertIs(first.text_model, second.text_model)
        self.assertIs(first.image_model, second.image_model)

    def test_prediction_services_share_the_symptom_model(self):
        self.assertIs(
            PredictionService().covid_symptom_model,
            PredictionService().covid_symptom_model,
        )

    async def test_image_inference_runs_in_a_worker_thread(self):
        threads = []

        def predict_image(image):
            threads.append(threading.current_thread())
            return "Normal", 0.8

        service = PredictionService(router=MagicMock(predict_image=predict_image))
        with patch("backend.modules.prediction.service.preprocess_image"):
            await service.predict_image(b"x", "image/png", "conv_1")

        self.assertIsNot(threads[0], threading.main_thread())

    async def test_text_inference_runs_in_a_worker_thread(self):
        threads = []

        def predict_text(features):
            threads.append(threading.current_thread())
            return "Negative", 0.8

        service = PredictionService(router=MagicMock(predict_text=predict_text))
        with patch(
            "backend.modules.prediction.service.preprocess_text", return_value={}
        ):
            await service.predict_text("{}", "conv_1")

        self.assertIsNot(threads[0], threading.main_thread())

    def test_model_file_is_read_once_when_two_requests_arrive_together(self):
        model = TextPredictionModel()

        def slow_load(path):
            time.sleep(0.05)
            return {"model": object(), "features": []}

        with patch("joblib.load", side_effect=slow_load) as load:
            workers = [threading.Thread(target=model.load) for _ in range(2)]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join()

        self.assertEqual(load.call_count, 1)


# --- 2. The production agent really gives the model its tools ----------------


def tool_call(name, arguments="{}", call_id="call_1"):
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {"id": call_id, "type": "function",
             "function": {"name": name, "arguments": arguments}}
        ],
    }


def final(text):
    return {"role": "assistant", "content": text}


class FakeToolModel:
    """Stands in for Groq: answers each call with the next scripted message."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []
        self.tool_choices = []

    async def complete_with_tools(self, messages, tools, tool_choice="auto"):
        self.calls.append(([dict(message) for message in messages], tools))
        self.tool_choices.append(tool_choice)
        if len(self.responses) > 1:
            return self.responses.pop(0)
        return self.responses[0]


class ProductionAgentTests(unittest.IsolatedAsyncioTestCase):
    setUp = agent_tests.AgentServiceTests.setUp

    def make_service(self, model):
        from backend.services.agent_service import AgentService

        return AgentService(
            object(),
            conversations=self.conversations,
            messages=self.messages,
            predictions=self.predictions,
            prediction_service=self.prediction_service,
            reports=self.reports,
            settings_provider=lambda: Settings(groq_api_key="test-key"),
            groq_client=model,
        )

    async def test_the_model_is_offered_the_four_tools(self):
        model = FakeToolModel(final("Hello."))

        await self.make_service(model).send_message("Hi", "conv_1")

        offered = {tool["function"]["name"] for tool in model.calls[0][1]}
        self.assertEqual(
            offered,
            {"save_collected_values", "confirm_values", "predict_text", "get_prediction"},
        )

    async def test_values_from_the_chat_are_saved_through_a_tool_call(self):
        model = FakeToolModel(
            tool_call("save_collected_values", '{"values": {"hemoglobin": 13.2}}'),
            final("Thanks. Please share the rest of your values."),
        )

        response = await self.make_service(model).send_message(
            "My hemoglobin is 13.2", "conv_1"
        )

        self.assertEqual(self.conversations.values["hemoglobin"], 13.2)
        self.assertIn("Please share the rest", response["message"])
        tool_reply = model.calls[1][0][-1]
        self.assertEqual(tool_reply["role"], "tool")
        self.assertEqual(tool_reply["tool_call_id"], "call_1")
        self.assertIn('"ok": true', tool_reply["content"])

    async def test_a_message_with_values_must_start_with_a_tool_call(self):
        model = FakeToolModel(
            tool_call("save_collected_values", '{"values": {"age": 45}}'),
            final("Thanks."),
        )

        await self.make_service(model).send_message(
            "I am a 45 year old male, hemoglobin 13.2", "conv_1"
        )

        self.assertEqual(model.tool_choices, ["required", "auto"])

    async def test_a_message_without_values_lets_the_model_choose(self):
        model = FakeToolModel(final("Hello. How can I help?"))

        await self.make_service(model).send_message("Hi, what can you do?", "conv_1")

        self.assertEqual(model.tool_choices, ["auto"])

    async def test_confirmed_values_run_the_blood_model(self):
        self.conversations = agent_tests.FakeConversations(
            {**self.values, "confirmation_status": "awaiting_confirmation"}
        )
        self.messages = agent_tests.FakeMessages(
            [{"role": "assistant", "content": agent_tests.CONFIRMATION_MARKER}]
        )
        stored = {
            "prediction_id": "pred_1", "conversation_id": "conv_1",
            "prediction": "negative", "confidence": 0.82, "guidance": "See a clinician.",
        }
        self.predictions = agent_tests.FakePredictions(stored)
        self.prediction_service.predict_text = AsyncMock(return_value={"prediction_id": "pred_1"})
        model = FakeToolModel(
            tool_call("confirm_values"),
            tool_call("predict_text", call_id="call_2"),
            final("Your result is ready."),
        )

        response = await self.make_service(model).send_message("CONFIRM", "conv_1")

        self.prediction_service.predict_text.assert_awaited_once()
        self.assertEqual(response["prediction_id"], "pred_1")
        self.assertIn("Recorded model result: negative", response["message"])

    async def test_a_tool_the_app_does_not_have_is_refused(self):
        model = FakeToolModel(tool_call("delete_everything"), final("Done."))

        with self.assertRaises(GeminiClientError):
            await self.make_service(model).send_message("Hi", "conv_1")

    async def test_a_model_that_never_stops_calling_tools_is_stopped(self):
        model = FakeToolModel(tool_call("get_prediction", '{"prediction_id": "pred_x"}'))

        with self.assertRaises(GeminiClientError):
            await self.make_service(model).send_message("Hi", "conv_1")
        self.assertLessEqual(len(model.calls), 6)


class GroqToolCallTests(unittest.IsolatedAsyncioTestCase):
    async def test_sends_the_tools_and_returns_the_model_message(self):
        message = tool_call("get_prediction")
        response = MagicMock(status_code=200)
        response.json.return_value = {"choices": [{"message": message}]}
        client = GroqClient(api_key="k", model="m")

        with patch("backend.shared.llm.groq_client.httpx.post", return_value=response) as post:
            result = await client.complete_with_tools(
                [{"role": "user", "content": "hi"}], [{"type": "function"}]
            )

        self.assertEqual(result, message)
        self.assertEqual(post.call_args.kwargs["json"]["tools"], [{"type": "function"}])

    async def test_provider_outage_maps_to_a_safe_error(self):
        client = GroqClient(api_key="k", model="m")

        with patch(
            "backend.shared.llm.groq_client.httpx.post", return_value=MagicMock(status_code=503)
        ):
            with self.assertRaises(GroqUnavailableError):
                await client.complete_with_tools([], [])


# --- 4. Scanned PDFs are read as images --------------------------------------


class ScannedPdfTests(unittest.TestCase):
    def test_scanned_pdf_pages_are_sent_as_images_not_as_a_pdf(self):
        page = Image.new("RGB", (400, 120), "white")
        ImageDraw.Draw(page).text((10, 50), "Hemoglobin 12.5 g/dL", fill="black")
        pdf = io.BytesIO()
        page.save(pdf, format="PDF")
        groq = MagicMock()
        groq.generate_image_content_sync.return_value = "Hemoglobin 12.5 g/dL"
        service = DocumentExtractionService(groq_api_key="k", groq_client=groq)

        import pytesseract

        with patch(
            "pytesseract.image_to_string",
            side_effect=pytesseract.TesseractNotFoundError(),
        ):
            result = service.extract_pdf(pdf.getvalue())

        self.assertEqual(result["extracted_text"], "Hemoglobin 12.5 g/dL")
        sent_type = groq.generate_image_content_sync.call_args.args[1]
        self.assertTrue(sent_type.startswith("image/"), sent_type)


# --- 5. Only chest X-rays reach the X-ray model -------------------------------


class FakeVision:
    def __init__(self, answer="YES", error=None):
        self.answer = answer
        self.error = error
        self.calls = 0

    async def generate_image_content(self, data, content_type, prompt):
        self.calls += 1
        if self.error:
            raise self.error
        return self.answer


class XrayCheckTests(unittest.IsolatedAsyncioTestCase):
    async def test_a_colourful_photo_is_rejected_without_asking_the_ai(self):
        vision = FakeVision("YES")

        problem = await XrayCheck(client=vision).problem(png_bytes(colourful_image()))

        self.assertEqual(problem, NOT_XRAY_MESSAGE)
        self.assertEqual(vision.calls, 0)

    async def test_a_grey_image_the_ai_says_is_not_an_xray_is_rejected(self):
        problem = await XrayCheck(client=FakeVision("NO")).problem(png_bytes(grey_image()))

        self.assertEqual(problem, NOT_XRAY_MESSAGE)

    async def test_a_grey_image_the_ai_confirms_is_accepted(self):
        problem = await XrayCheck(client=FakeVision("YES")).problem(png_bytes(grey_image()))

        self.assertIsNone(problem)

    async def test_when_the_ai_check_fails_the_colour_check_still_decides(self):
        check = XrayCheck(client=FakeVision(error=GroqUnavailableError()))

        self.assertIsNone(await check.problem(png_bytes(grey_image())))

    async def test_upload_of_a_non_xray_returns_422_before_the_model_runs(self):
        predict_image = AsyncMock()

        with (
            patch(
                "backend.modules.prediction.router.PredictionService",
                return_value=SimpleNamespace(predict_image=predict_image),
            ),
            patch(
                "backend.modules.prediction.router.XrayCheck",
                return_value=SimpleNamespace(problem=AsyncMock(return_value=NOT_XRAY_MESSAGE)),
            ),
        ):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=main.app), base_url="http://test"
            ) as client:
                response = await client.post(
                    "/api/v1/predict/image",
                    files={"file": ("cat.png", png_bytes(colourful_image()), "image/png")},
                )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "NOT_A_CHEST_XRAY")
        predict_image.assert_not_awaited()


class XrayWordingTests(unittest.TestCase):
    def test_a_confident_xray_result_says_the_model_is_untested(self):
        result = assess({"prediction": "Covid", "confidence": 0.95, "model_type": "image"})

        self.assertEqual(result["level"], "covid")
        self.assertIn("research model", result["title"])
        self.assertIn("not been tested on new patients", result["message"])

    def test_a_confident_blood_result_keeps_its_wording(self):
        result = assess({"prediction": "Positive", "confidence": 0.95, "model_type": "text"})

        self.assertEqual(result["title"], "This looks like COVID-19")


if __name__ == "__main__":
    unittest.main()
