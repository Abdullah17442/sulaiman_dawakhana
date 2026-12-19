"""COVID-19 blood-count pipeline inference."""

import threading
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TEXT_MODEL_PATH = PROJECT_ROOT / "trained_models" / "covid_text_model" / "covid(text).joblib"


class TextPredictionModel:
    def __init__(self, model_path: str | Path = DEFAULT_TEXT_MODEL_PATH) -> None:
        self.model_path = Path(model_path)
        self.pipeline: Any = None
        self.features: list[str] = []
        # One copy is shared by all requests; load it once and run one prediction
        # at a time, so concurrent requests cannot load it twice or race.
        self._lock = threading.RLock()

    def load(self) -> None:
        if self.pipeline is not None:
            return
        with self._lock:
            if self.pipeline is not None:
                return
            if not self.model_path.is_file():
                raise FileNotFoundError(f"Text model not found: {self.model_path}")
            import joblib

            bundle = joblib.load(self.model_path)
            self.features = list(bundle["features"])
            self.pipeline = bundle["model"]

    def predict(self, features: dict[str, Any]) -> tuple[str, float]:
        with self._lock:
            return self._predict(features)

    def _predict(self, features: dict[str, Any]) -> tuple[str, float]:
        import pandas as pd

        self.load()
        missing = [name for name in self.features if name not in features]
        if missing:
            raise ValueError(f"Missing text model features: {', '.join(missing)}")

        frame = pd.DataFrame([[features[name] for name in self.features]], columns=self.features)
        predicted = int(self.pipeline.predict(frame)[0])
        label = "Positive" if predicted == 1 else "Negative"

        confidence = None
        if hasattr(self.pipeline, "predict_proba"):
            probabilities = self.pipeline.predict_proba(frame)[0]
            classes = list(getattr(self.pipeline, "classes_", [0, 1]))
            try:
                confidence = float(probabilities[classes.index(predicted)])
            except (ValueError, IndexError):
                confidence = None
        if confidence is None:
            confidence = 1.0
        return label, confidence
