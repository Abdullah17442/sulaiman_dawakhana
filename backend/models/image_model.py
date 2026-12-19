"""COVID-19 EfficientNet-B0 image inference."""

import threading
from pathlib import Path
from typing import Any

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_IMAGE_MODEL_PATH = PROJECT_ROOT / "trained_models" / "covid_image_model" / "covid(images).pt"


class ImagePredictionModel:
    def __init__(self, model_path: str | Path = DEFAULT_IMAGE_MODEL_PATH) -> None:
        self.model_path = Path(model_path)
        self.model: Any = None
        self.classes: list[str] = []
        self.image_size = 224
        # One copy is shared by all requests; see TextPredictionModel.
        self._lock = threading.RLock()

    def load(self) -> None:
        if self.model is not None:
            return
        with self._lock:
            if self.model is None:
                self._load()

    def _load(self) -> None:
        if not self.model_path.is_file():
            raise FileNotFoundError(f"Image model not found: {self.model_path}")

        import torch
        from torchvision import models

        checkpoint = torch.load(self.model_path, map_location="cpu", weights_only=False)
        config = checkpoint.get("config", {})
        self.classes = list(checkpoint.get("classes", ["Covid", "Normal", "Viral_Pneumonia"]))
        self.image_size = int(config.get("img_size", 224))
        dropout = float(config.get("dropout", 0.4))

        model = models.efficientnet_b0(weights=None)
        in_features = model.classifier[1].in_features
        model.classifier = torch.nn.Sequential(
            torch.nn.Dropout(p=dropout),
            torch.nn.Linear(in_features, len(self.classes)),
        )
        model.load_state_dict(checkpoint["model"], strict=True)
        model.eval()
        self.model = model

    def predict(self, image: Image.Image) -> tuple[str, float]:
        with self._lock:
            return self._predict(image)

    def _predict(self, image: Image.Image) -> tuple[str, float]:
        import torch
        from torchvision import transforms

        self.load()
        tensor = transforms.Compose(
            [
                transforms.Resize((self.image_size, self.image_size)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406],
                    std=[0.229, 0.224, 0.225],
                ),
            ]
        )(image.convert("RGB")).unsqueeze(0)

        with torch.inference_mode():
            probabilities = torch.softmax(self.model(tensor), dim=1)[0]
        confidence, index = torch.max(probabilities, dim=0)
        return self.classes[int(index.item())], float(confidence.item())
