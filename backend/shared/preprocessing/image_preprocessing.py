"""Validate and preprocess uploaded chest X-ray images."""

from io import BytesIO

from PIL import Image, UnidentifiedImageError


def preprocess_image(image_bytes: bytes) -> Image.Image:
    if not image_bytes:
        raise ValueError("The uploaded image is empty.")
    try:
        image = Image.open(BytesIO(image_bytes))
        image.verify()
        image = Image.open(BytesIO(image_bytes))
        image.load()
        if image.format not in {"JPEG", "PNG", "WEBP"}:
            raise ValueError("Unsupported image format.")
        return image.convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("The uploaded file is not a valid image.") from exc
