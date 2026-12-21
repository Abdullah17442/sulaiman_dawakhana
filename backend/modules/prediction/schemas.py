from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.guardrails.input_validation import MAX_MESSAGE_LENGTH


class TextPredictionRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    text: str | None = Field(default=None, min_length=1, max_length=MAX_MESSAGE_LENGTH)
    conversation_id: str | None = None
    sex: str | int | float | None = None
    age: float | None = Field(default=None, ge=0, le=120)
    # Counts are accepted in any unit labs print; preprocessing converts them.
    leukocytes: float | None = Field(default=None, ge=0, le=1_000_000)
    neutrophilsP: float | None = Field(default=None, ge=0, le=100)
    lymphocytesP: float | None = Field(default=None, ge=0, le=100)
    monocytesP: float | None = Field(default=None, ge=0, le=100)
    eosinophilsP: float | None = Field(default=None, ge=0, le=100)
    basophilsP: float | None = Field(default=None, ge=0, le=100)
    neutrophils: float | None = Field(default=None, ge=0, le=1_000_000)
    lymphocytes: float | None = Field(default=None, ge=0, le=1_000_000)
    monocytes: float | None = Field(default=None, ge=0, le=1_000_000)
    eosinophils: float | None = Field(default=None, ge=0, le=1_000_000)
    basophils: float | None = Field(default=None, ge=0, le=1_000_000)
    redbloodcells: float | None = Field(default=None, ge=0, le=10_000_000)
    mcv: float | None = Field(default=None, ge=0, le=1000)
    mch: float | None = Field(default=None, ge=0, le=1000)
    mchc: float | None = Field(default=None, ge=0, le=1000)
    rdwP: float | None = Field(default=None, ge=0, le=100)
    hemoglobin: float | None = Field(default=None, ge=0, le=1000)
    hematocritP: float | None = Field(default=None, ge=0, le=100)
    platelets: float | None = Field(default=None, ge=0, le=5_000_000)
    mpv: float | None = Field(default=None, ge=0, le=1000)

    @model_validator(mode="after")
    def validate_input(self) -> "TextPredictionRequest":
        if self.text:
            return self
        structured_fields = [
            "sex",
            "age",
            "leukocytes",
            "neutrophilsP",
            "lymphocytesP",
            "monocytesP",
            "eosinophilsP",
            "basophilsP",
            "neutrophils",
            "lymphocytes",
            "monocytes",
            "eosinophils",
            "basophils",
            "redbloodcells",
            "mcv",
            "mch",
            "mchc",
            "rdwP",
            "hemoglobin",
            "hematocritP",
            "platelets",
            "mpv",
        ]
        missing = [name for name in structured_fields if getattr(self, name) is None]
        if missing:
            raise ValueError(
                "Provide text or all structured blood-count fields; "
                f"missing: {', '.join(missing)}"
            )
        return self


class PredictionResponse(BaseModel):
    prediction_id: str
    conversation_id: str | None
    model_type: str
    prediction: str
    confidence: float | None = None
    guidance: str
    created_at: datetime
