"""Convert structured text-model input into exact training feature names."""

import json
from typing import Any


TEXT_FEATURE_NAMES = [
    "sex", "age", "leukocytes", "neutrophilsP", "lymphocytesP",
    "monocytesP", "eosinophilsP", "basophilsP", "neutrophils",
    "lymphocytes", "monocytes", "eosinophils", "basophils",
    "redbloodcells", "mcv", "mch", "mchc", "rdwP", "hemoglobin",
    "hematocritP", "platelets", "mpv",
]


def preprocess_text(text: str | None = None, **features: Any) -> dict[str, Any]:
    values: dict[str, Any] = dict(features)
    if text:
        try:
            parsed = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            parsed = None
        if isinstance(parsed, dict):
            values.update(parsed)
        elif not values:
            raise ValueError(
                "Text predictions require structured JSON or all blood-count fields."
            )

    missing = [name for name in TEXT_FEATURE_NAMES if name not in values]
    if missing:
        raise ValueError(f"Missing text model features: {', '.join(missing)}")

    result: dict[str, Any] = {}
    for name in TEXT_FEATURE_NAMES:
        value = values[name]
        if name == "sex":
            if isinstance(value, str):
                normalized = value.strip().lower()
                if normalized in {"male", "m", "1", "true"}:
                    result[name] = 1
                elif normalized in {"female", "f", "0", "false"}:
                    result[name] = 0
                else:
                    raise ValueError("sex must be male/female or 0/1")
            else:
                result[name] = float(value)
        else:
            result[name] = float(value)
    return result
