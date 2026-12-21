import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
from fastapi import HTTPException
from pymongo.errors import ServerSelectionTimeoutError

from backend.main import app, ping_db


class PingDatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_success_when_mongodb_ping_succeeds(self) -> None:
        client = SimpleNamespace(admin=SimpleNamespace(command=AsyncMock()))
        request = SimpleNamespace(
            app=SimpleNamespace(state=SimpleNamespace(mongodb_client=client))
        )

        result = await ping_db(request)

        self.assertEqual(
            result,
            {"ok": True, "message": "Connection established"},
        )
        client.admin.command.assert_awaited_once_with("ping")

    async def test_returns_service_unavailable_when_mongodb_ping_fails(self) -> None:
        client = SimpleNamespace(
            admin=SimpleNamespace(
                command=AsyncMock(
                    side_effect=ServerSelectionTimeoutError("connection timed out")
                )
            )
        )
        request = SimpleNamespace(
            app=SimpleNamespace(state=SimpleNamespace(mongodb_client=client))
        )

        with self.assertRaises(HTTPException) as error:
            await ping_db(request)

        self.assertEqual(error.exception.status_code, 503)
        self.assertEqual(error.exception.detail, "MongoDB is unreachable")

    async def test_cors_preflight_allows_local_frontend_origin(self) -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.options(
                "/api/v1/health",
                headers={
                    "Origin": "http://localhost:3000",
                    "Access-Control-Request-Method": "GET",
                },
            )

        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://localhost:3000",
        )
        self.assertEqual(response.headers["access-control-allow-credentials"], "true")
