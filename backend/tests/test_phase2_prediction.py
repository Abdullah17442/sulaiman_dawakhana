import io
import unittest

import httpx
from PIL import Image

from backend.main import app
from backend.modules.prediction.ml.image_model import ImagePredictionModel
from backend.modules.prediction.ml.text_model import TextPredictionModel
from backend.shared.preprocessing.image_preprocessing import preprocess_image
from backend.shared.preprocessing.text_preprocessing import preprocess_text


TEXT_FEATURES = {
    "sex": 1,
    "age": 45,
    "leukocytes": 6.0,
    "neutrophilsP": 55,
    "lymphocytesP": 35,
    "monocytesP": 8,
    "eosinophilsP": 2,
    "basophilsP": 1,
    "neutrophils": 3.3,
    "lymphocytes": 2.1,
    "monocytes": 0.48,
    "eosinophils": 0.12,
    "basophils": 0.06,
    "redbloodcells": 4.8,
    "mcv": 90,
    "mch": 30,
    "mchc": 33,
    "rdwP": 12.5,
    "hemoglobin": 14,
    "hematocritP": 42,
    "platelets": 250,
    "mpv": 9,
}


class Phase2ModelFixtureTests(unittest.TestCase):
    def test_text_preprocessing_normalizes_sex_and_order(self) -> None:
        processed = preprocess_text(sex="male", **{k: v for k, v in TEXT_FEATURES.items() if k != "sex"})
        self.assertEqual(processed["sex"], 1)
        self.assertEqual(len(processed), 22)

    def test_text_model_accepts_structured_fixture(self) -> None:
        label, confidence = TextPredictionModel().predict(TEXT_FEATURES)
        self.assertIn(label, {"Positive", "Negative"})
        self.assertGreaterEqual(confidence, 0)
        self.assertLessEqual(confidence, 1)

    def test_image_model_accepts_png_fixture(self) -> None:
        buffer = io.BytesIO()
        Image.new("RGB", (224, 224), (128, 128, 128)).save(buffer, format="PNG")
        image = preprocess_image(buffer.getvalue())
        label, confidence = ImagePredictionModel().predict(image)
        self.assertIn(label, {"Covid", "Normal", "Viral_Pneumonia"})
        self.assertGreaterEqual(confidence, 0)
        self.assertLessEqual(confidence, 1)

    def test_image_preprocessing_rejects_invalid_content(self) -> None:
        with self.assertRaises(ValueError):
            preprocess_image(b"not an image")


class Phase2APITest(unittest.IsolatedAsyncioTestCase):
    async def test_text_endpoint_accepts_structured_fixture(self) -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/predict/text",
                json=TEXT_FEATURES,
            )
        self.assertIn(response.status_code, {200, 503})
        if response.status_code == 200:
            body = response.json()
            self.assertIn(body["data"]["model_type"], {"text"})

    async def test_image_endpoint_rejects_fake_png_content(self) -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/predict/image",
                files={"file": ("scan.png", b"not an image", "image/png")},
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["error"]["code"],
            "SCHEMA_VALIDATION_ERROR",
        )

    async def test_chat_history_requires_conversation_id(self) -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/chat/history")
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
