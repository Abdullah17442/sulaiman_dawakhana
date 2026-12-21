import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.chat import router as chat_router
from backend.covid_symptom_screening import router as covid_symptom_screening_router
from backend.documents import router as documents_router
from backend.core.http.errors import (
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from backend.modules.health.router import router as health_router
from backend.modules.prediction.router import router as prediction_router
from backend.core import get_settings
from backend.core.database.setup import init_database

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.settings = settings
    app.state.mongodb_client = None
    if settings.mongodb_uri:
        app.state.mongodb_client = AsyncMongoClient(
            settings.mongodb_uri,
            serverSelectionTimeoutMS=settings.mongodb_server_selection_timeout_ms,
            tz_aware=True,
        )
        app.state.mongodb_database = app.state.mongodb_client[
            settings.mongodb_database
        ]
        try:
            await init_database(app.state.mongodb_database)
        except PyMongoError:
            logger.exception("MongoDB collection initialization failed")
    try:
        yield
    finally:
        if app.state.mongodb_client is not None:
            await app.state.mongodb_client.close()


app = FastAPI(title="Doctor AI API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)
app.include_router(health_router, prefix="/api/v1")
app.include_router(prediction_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(covid_symptom_screening_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")


@app.get("/")
@app.get("/ping-db")
async def ping_db(request: Request) -> dict[str, object]:
    client = getattr(request.app.state, "mongodb_client", None)
    if client is None:
        raise HTTPException(
            status_code=503,
            detail="MongoDB is not configured",
        )
    try:
        await client.admin.command("ping")
    except PyMongoError as exc:
        logger.exception("MongoDB ping failed")
        raise HTTPException(
            status_code=503,
            detail="MongoDB is unreachable",
        ) from exc

    return {"ok": True, "message": "Connection established"}
