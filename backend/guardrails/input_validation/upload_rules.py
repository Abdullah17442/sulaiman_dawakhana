"""Which files may be uploaded, and the errors returned for the rest.

Size limits come from settings (MAX_IMAGE_SIZE_BYTES, MAX_DOCUMENT_SIZE_BYTES)
so they can be changed per deployment; they are passed in here.
"""

from dataclasses import dataclass

UploadError = tuple[int, str, str]

IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})


@dataclass(frozen=True)
class UploadRule:
    accepted_types: frozenset[str]
    unsupported_message: str
    too_large_message: str


IMAGE_UPLOAD = UploadRule(
    accepted_types=IMAGE_TYPES,
    unsupported_message="Only JPEG, PNG, and WebP images are supported.",
    too_large_message="The uploaded image exceeds the maximum allowed size.",
)

DOCUMENT_UPLOAD = UploadRule(
    accepted_types=IMAGE_TYPES | {"application/pdf"},
    unsupported_message="Only PDF, JPEG, PNG, and WebP documents are supported.",
    too_large_message="The uploaded document exceeds the maximum allowed size.",
)


def unsupported_type_error(rule: UploadRule, content_type: str | None) -> UploadError | None:
    if content_type in rule.accepted_types:
        return None
    return 415, "UNSUPPORTED_MEDIA_TYPE", rule.unsupported_message


def too_large_error(rule: UploadRule, size: int, max_bytes: int) -> UploadError | None:
    if size <= max_bytes:
        return None
    return 413, "FILE_TOO_LARGE", rule.too_large_message
