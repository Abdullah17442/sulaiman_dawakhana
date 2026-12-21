from fastapi import APIRouter, File, Form, Request, UploadFile
from pathlib import PurePath

from backend.core.http.errors import api_error
from backend.core import get_settings
from backend.guardrails.input_validation import (
    IMAGE_UPLOAD,
    XrayCheck,
    too_large_error,
    unsupported_type_error,
)
from backend.modules.prediction.schemas import TextPredictionRequest
from backend.modules.prediction.public import PredictionService

router = APIRouter(prefix="/predict", tags=["prediction"])


@router.post("/text")
async def predict_text(request: TextPredictionRequest, http_request: Request):
    database = getattr(http_request.app.state, "mongodb_database", None)
    service = PredictionService(database=database)
    feature_names = {
        "sex", "age", "leukocytes", "neutrophilsP", "lymphocytesP",
        "monocytesP", "eosinophilsP", "basophilsP", "neutrophils",
        "lymphocytes", "monocytes", "eosinophils", "basophils",
        "redbloodcells", "mcv", "mch", "mchc", "rdwP", "hemoglobin",
        "hematocritP", "platelets", "mpv",
    }
    features = {
        name: getattr(request, name)
        for name in feature_names
        if getattr(request, name) is not None
    }
    try:
        result = await service.predict_text(
            request.text,
            request.conversation_id,
            features=features,
            announce=True,
        )
    except ValueError as exc:
        return api_error(422, "SCHEMA_VALIDATION_ERROR", str(exc))
    except FileNotFoundError as exc:
        return api_error(503, "AI_SERVICE_UNAVAILABLE", str(exc))
    return {"data": result}


@router.post("/image")
async def predict_image(
    file: UploadFile = File(...),
    conversation_id: str | None = Form(default=None),
    http_request: Request = None,
):
    if error := unsupported_type_error(IMAGE_UPLOAD, file.content_type):
        return api_error(*error)

    max_bytes = get_settings().max_image_size_bytes
    data = await file.read(max_bytes + 1)
    if error := too_large_error(IMAGE_UPLOAD, len(data), max_bytes):
        return api_error(*error)
    if problem := await XrayCheck().problem(data):
        return api_error(422, "NOT_A_CHEST_XRAY", problem)
    filename = PurePath(file.filename or "upload").name
    database = getattr(http_request.app.state, "mongodb_database", None)
    service = PredictionService(database=database)
    try:
        result = await service.predict_image(
            data,
            file.content_type or "",
            conversation_id,
            filename=filename,
            announce=True,
        )
    except ValueError as exc:
        return api_error(422, "SCHEMA_VALIDATION_ERROR", str(exc))
    except FileNotFoundError as exc:
        return api_error(503, "AI_SERVICE_UNAVAILABLE", str(exc))
    return {"data": result}
