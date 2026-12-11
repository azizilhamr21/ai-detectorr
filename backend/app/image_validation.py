"""Validate image bytes without trusting the filename or browser MIME type."""
from io import BytesIO

from PIL import Image, UnidentifiedImageError

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 20_000_000
MAX_DIMENSION = 8192
ALLOWED_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


class ImageValidationError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def validate_image(data: bytes, declared_type: str | None = None) -> dict:
    if not data:
        raise ImageValidationError(400, "empty_file", "The uploaded file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ImageValidationError(413, "file_too_large", "Maximum file size is 10 MiB.")

    try:
        with Image.open(BytesIO(data)) as image:
            image_format = image.format
            width, height = image.size
            if image_format not in ALLOWED_FORMATS:
                raise ImageValidationError(415, "unsupported_format", "Only JPEG, PNG and WEBP are supported.")
            if width < 1 or height < 1 or max(width, height) > MAX_DIMENSION or width * height > MAX_PIXELS:
                raise ImageValidationError(413, "image_too_large", "Image dimensions exceed the allowed limit.")
            actual_type = ALLOWED_FORMATS[image_format]
            mime = (declared_type or "").split(";", 1)[0].strip().lower()
            if mime not in {"", "application/octet-stream", actual_type}:
                raise ImageValidationError(415, "mime_mismatch", "Declared MIME type does not match the image.")
            if getattr(image, "is_animated", False) or getattr(image, "n_frames", 1) > 1:
                raise ImageValidationError(415, "animated_image", "Animated images are not supported yet.")
            image.verify()
        # verify() checks file integrity but does not fully decode every format.
        with Image.open(BytesIO(data)) as image:
            image.load()
            mode = image.mode
    except Image.DecompressionBombError as exc:
        raise ImageValidationError(413, "image_too_large", "Image dimensions exceed the allowed limit.") from exc
    except UnidentifiedImageError as exc:
        raise ImageValidationError(415, "invalid_image", "File is not a recognized image.") from exc
    except (OSError, ValueError, SyntaxError, EOFError) as exc:
        raise ImageValidationError(422, "corrupt_image", "Image cannot be decoded safely.") from exc

    return {"format": image_format, "mime_type": actual_type, "width": width,
            "height": height, "mode": mode, "size_bytes": len(data)}
