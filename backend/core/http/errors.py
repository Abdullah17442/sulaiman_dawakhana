"""FastAPI exception handlers using the shared API error envelope."""

import logging
import uuid

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class PredictionNotFoundError(ValueError):
    """Raised when a prediction is not associated with the active conversation."""


def api_error(
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, str | None]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    request_id = f"req_{uuid.uuid4().hex}"
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or [],
                "request_id": request_id,
            }
        },
        headers=headers,
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    details = [
        {
            "field": ".".join(str(part) for part in error["loc"] if part != "body"),
            "issue": error["msg"],
        }
        for error in exc.errors()
    ]
    return api_error(
        422,
        "SCHEMA_VALIDATION_ERROR",
        "The request could not be processed.",
        details,
    )


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    errors = {
        404: ("NOT_FOUND", "The requested resource was not found."),
        413: ("FILE_TOO_LARGE", "The uploaded file exceeds the allowed size."),
        415: ("UNSUPPORTED_MEDIA_TYPE", "The request media type is not supported."),
        429: ("RATE_LIMITED", "Too many requests. Please try again later."),
        503: ("AI_SERVICE_UNAVAILABLE", "The service is temporarily unavailable."),
    }
    code, message = errors.get(
        exc.status_code,
        ("HTTP_ERROR", "The request could not be completed."),
    )
    return api_error(exc.status_code, code, message, headers=exc.headers)


async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    logger.exception("Unhandled API error for %s %s", request.method, request.url.path)
    return api_error(
        500,
        "INTERNAL_ERROR",
        "An unexpected error occurred. Please try again.",
    )
