"""Checks that an upload is a chest X-ray before the X-ray model sees it.

The X-ray model gives one of its three labels for any picture, so a photo of a
cat would still get "Covid", "Normal" or "Viral pneumonia". Two checks run
before it:

1. Colour (free, no network): chest X-rays are grey, so a clearly colourful
   picture is rejected.
2. Vision AI (when GROQ_API_KEY is set): a short "is this a chest X-ray?"
   question to the vision-capable Groq model. If that call fails, the colour
   check alone decides, so an outage does not block real X-rays.
"""

import io
import logging
import re
from typing import Any, Callable

import numpy as np
from PIL import Image, UnidentifiedImageError

from backend.core.settings import Settings, get_settings
from backend.shared.llm.groq_client import GroqClient

NOT_XRAY_MESSAGE = (
    "This does not look like a chest X-ray. The X-ray model only works on chest "
    "X-rays, so please upload a clear chest X-ray image (JPEG, PNG or WebP)."
)

# Hasler-Suesstrunk colourfulness: about 0 for grey images, a few points for a
# tinted photo of an X-ray, and well above 25 for ordinary colour photos.
COLOURFULNESS_LIMIT = 25.0
VISION_IMAGE_SIZE = 768
VISION_PROMPT = (
    "Is this image a medical chest X-ray (a radiograph of a human chest)? "
    "Answer with only YES or NO."
)
_NO = re.compile(r"\W*NO\b")

logger = logging.getLogger(__name__)


def colourfulness(image: Image.Image) -> float:
    rgb = np.asarray(image.convert("RGB").resize((128, 128)), dtype=float)
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    rg = red - green
    yb = 0.5 * (red + green) - blue
    return float(
        np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())
    )


def _small_jpeg(image: Image.Image) -> bytes:
    copy = image.convert("RGB")
    copy.thumbnail((VISION_IMAGE_SIZE, VISION_IMAGE_SIZE))
    buffer = io.BytesIO()
    copy.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


class XrayCheck:
    def __init__(
        self,
        client: Any | None = None,
        settings_provider: Callable[[], Settings] = get_settings,
    ) -> None:
        self.client = client
        self.settings_provider = settings_provider

    def _vision_client(self) -> Any | None:
        if self.client is not None:
            return self.client
        settings = self.settings_provider()
        if not settings.groq_api_key:
            return None
        return GroqClient(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            timeout_ms=settings.groq_timeout_ms,
        )

    async def problem(self, image_bytes: bytes) -> str | None:
        """A message for the user when the upload is not a chest X-ray, else None."""
        try:
            image = Image.open(io.BytesIO(image_bytes))
            image.load()
        except (UnidentifiedImageError, OSError):
            return None  # Not an image at all: image preprocessing rejects it.
        if colourfulness(image) > COLOURFULNESS_LIMIT:
            return NOT_XRAY_MESSAGE
        client = self._vision_client()
        if client is None:
            return None
        try:
            answer = await client.generate_image_content(
                _small_jpeg(image), "image/jpeg", VISION_PROMPT
            )
        except Exception:  # An outage must not block real X-rays.
            logger.warning("X-ray vision check failed; using the colour check only", exc_info=True)
            return None
        if _NO.match(answer.strip().upper()):
            return NOT_XRAY_MESSAGE
        return None
