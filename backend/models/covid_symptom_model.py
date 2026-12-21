"""Inference for the separate COVID symptom-and-exposure screening model."""

import json
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_DIRECTORY = PROJECT_ROOT / "trained_models" / "covid_symptom_model"
DEFAULT_MODEL_PATH = MODEL_DIRECTORY / "covid_symptoms.json"
DEFAULT_METADATA_PATH = MODEL_DIRECTORY / "metadata.json"
ABSTAIN_LOW = 0.10
ABSTAIN_HIGH = 0.25


class CovidSymptomModel:
    def __init__(
        self,
        model_path: str | Path = DEFAULT_MODEL_PATH,
        metadata_path: str | Path = DEFAULT_METADATA_PATH,
    ) -> None:
        self.model_path = Path(model_path)
        self.metadata_path = Path(metadata_path)
        self.booster: Any = None
        self.features: list[str] = []
        self.threshold = 0.15
        # One copy is shared by all requests; see TextPredictionModel.
        self._lock = threading.RLock()

    def load(self) -> None:
        if self.booster is not None:
            return
        with self._lock:
            if self.booster is None:
                self._load()

    def _load(self) -> None:
        if not self.model_path.is_file():
            raise FileNotFoundError(f"COVID symptom model not found: {self.model_path}")
        if not self.metadata_path.is_file():
            raise FileNotFoundError(
                f"COVID symptom model metadata not found: {self.metadata_path}"
            )
        import xgboost as xgb

        metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        features = metadata.get("features")
        threshold = metadata.get("recommended_screening_threshold")
        if (
            not isinstance(features, list)
            or not features
            or not all(isinstance(name, str) for name in features)
            or not isinstance(threshold, (int, float))
            or not 0 < threshold < 1
        ):
            raise ValueError("COVID symptom model metadata is invalid.")

        booster = xgb.Booster()
        booster.load_model(str(self.model_path))
        self.booster = booster
        self.features = features
        self.threshold = float(threshold)

    def predict(self, features: dict[str, int]) -> str:
        with self._lock:
            return self._predict(features)

    def _predict(self, features: dict[str, int]) -> str:
        import numpy as np
        import xgboost as xgb

        self.load()
        missing = [name for name in self.features if name not in features]
        extra = sorted(set(features) - set(self.features))
        if missing or extra:
            raise ValueError(
                "COVID symptom model inputs do not match its feature list."
            )
        if any(value not in {0, 1} for value in features.values()):
            raise ValueError("COVID symptom model inputs must be binary.")

        row = np.asarray([[features[name] for name in self.features]], dtype=float)
        probability = float(
            self.booster.predict(xgb.DMatrix(row, feature_names=self.features))[0]
        )
        if not np.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError("COVID symptom model returned an invalid score.")
        if ABSTAIN_LOW <= probability < ABSTAIN_HIGH:
            return "Screen inconclusive"
        positive_threshold = max(self.threshold, ABSTAIN_HIGH)
        return (
            "Screen positive"
            if probability >= positive_threshold
            else "Screen negative"
        )


@lru_cache(maxsize=1)
def shared_covid_symptom_model() -> CovidSymptomModel:
    """The one copy used by every request, so the model file is read only once."""
    return CovidSymptomModel()
