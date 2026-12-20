"""Security validators for uploaded item and proof images."""

import os

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


def validate_uploaded_image(uploaded_file) -> None:
    """Validate file size, extension, and actual image header integrity via Pillow."""
    if not uploaded_file:
        return

    max_bytes = getattr(settings, "MAX_UPLOAD_IMAGE_SIZE_MB", 5) * 1024 * 1024
    if uploaded_file.size > max_bytes:
        raise ValidationError(
            f"Image file size must not exceed {getattr(settings, 'MAX_UPLOAD_IMAGE_SIZE_MB', 5)} MB."
        )

    ext = os.path.splitext(uploaded_file.name or "")[1].lower()
    allowed_exts = getattr(settings, "ALLOWED_IMAGE_EXTENSIONS", {".jpg", ".jpeg", ".png", ".webp"})
    if ext not in allowed_exts:
        raise ValidationError("Only JPG, JPEG, PNG, and WebP images are allowed.")

    try:
        pos = uploaded_file.tell()
    except Exception:
        pos = None

    try:
        img = Image.open(uploaded_file)
        img.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError("The uploaded file is not a valid or supported image.") from exc
    finally:
        if pos is not None:
            try:
                uploaded_file.seek(pos)
            except Exception:
                pass
