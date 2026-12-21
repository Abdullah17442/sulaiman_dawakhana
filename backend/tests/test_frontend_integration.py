"""Behaviors the Next.js API client relies on (API-Contract.md section 5)."""

import io
import unittest
from datetime import timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
from PIL import Image

from backend import main


class ImageUploadFormTests(unittest.IsolatedAsyncioTestCase):
    async def test_image_upload_continues_the_conversation_sent_in_the_form(self) -> None:
        buffer = io.BytesIO()
        Image.new("RGB", (8, 8)).save(buffer, format="PNG")
        predict_image = AsyncMock(return_value={"prediction_id": "pred_1"})

        # The X-ray check is tested in test_production_fixes.py; pass it here.
        with (
            patch(
                "backend.modules.prediction.router.PredictionService",
                return_value=SimpleNamespace(predict_image=predict_image),
            ),
            patch(
                "backend.modules.prediction.router.XrayCheck",
                return_value=SimpleNamespace(problem=AsyncMock(return_value=None)),
            ),
        ):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=main.app), base_url="http://test"
            ) as client:
                response = await client.post(
                    "/api/v1/predict/image",
                    files={"file": ("scan.png", buffer.getvalue(), "image/png")},
                    data={"conversation_id": "conv_abc123"},
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(predict_image.await_args.args[2], "conv_abc123")


class StoredTimestampTests(unittest.IsolatedAsyncioTestCase):
    async def test_stored_timestamps_are_read_back_as_utc(self) -> None:
        created_clients = []
        real_client = main.AsyncMongoClient

        def connect(*args, **kwargs):
            client = real_client(*args, **kwargs)
            created_clients.append(client)
            return client

        settings = SimpleNamespace(
            mongodb_uri="mongodb://localhost:1", mongodb_database="test"
        )
        with (
            patch.object(main, "get_settings", return_value=settings),
            patch.object(main, "AsyncMongoClient", side_effect=connect),
            patch.object(main, "init_database", AsyncMock()),
        ):
            async with main.lifespan(SimpleNamespace(state=SimpleNamespace())):
                options = created_clients[0].codec_options

        self.assertTrue(options.tz_aware)
        self.assertIn(options.tzinfo, (None, timezone.utc))


if __name__ == "__main__":
    unittest.main()
