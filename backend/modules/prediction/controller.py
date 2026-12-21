"""Coordinates prediction API requests with prediction services."""

from backend.modules.prediction.public import PredictionService


class PredictionController:
    def __init__(self, service: PredictionService | None = None) -> None:
        self.service = service or PredictionService()
