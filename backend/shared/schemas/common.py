"""Shared Pydantic response and request models."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class APIErrorDetail(BaseModel):
    field: str | None = None
    issue: str


class APIError(BaseModel):
    code: str
    message: str
    details: list[APIErrorDetail] = []
    request_id: str


class ErrorEnvelope(BaseModel):
    error: APIError


class DataEnvelope(BaseModel):
    model_config = ConfigDict(extra="allow")

    data: dict[str, Any]
