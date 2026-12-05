"""Real structural validation via Pillow: the bytes must actually decode as an image, the SNIFFED format (never
the filename extension) must be one of the supported ones, and dimensions/size are checked against configured
limits. Pillow's own decompression-bomb guard (Image.MAX_IMAGE_PIXELS) is left enabled and enforced explicitly here too.
"""
from __future__ import annotations

from app.schemas.image import ValidationIssue, ValidationResult

_SUPPORTED_PIL_FORMATS = {"PNG": "png", "JPEG": "jpeg", "WEBP": "webp"}


def validate_image_bytes(data: bytes, *, max_width: int, max_height: int, max_file_size_bytes: int) -> tuple[ValidationResult, str | None, tuple[int, int] | None]:
    """Returns (result, sniffed_format_or_None, (width, height)_or_None). Never trusts a filename extension."""
    issues: list[ValidationIssue] = []
    if not data:
        return ValidationResult(valid=False, issues=[ValidationIssue(problem="image data is empty")]), None, None
    if len(data) > max_file_size_bytes:
        issues.append(ValidationIssue(problem=f"image is {len(data)} bytes, exceeding the {max_file_size_bytes} byte limit"))

    try:
        import io

        from PIL import Image

        with Image.open(io.BytesIO(data)) as img:
            img.verify()  # cheap structural check; re-open below since verify() leaves the image unusable
        with Image.open(io.BytesIO(data)) as img:
            fmt = img.format
            width, height = img.size
    except Exception as exc:  # noqa: BLE001 - any decode failure is a validation issue, not a crash
        return ValidationResult(valid=False, issues=[ValidationIssue(problem=f"not a valid image: {exc}")]), None, None

    if fmt not in _SUPPORTED_PIL_FORMATS:
        issues.append(ValidationIssue(problem=f"unsupported image format '{fmt}'; only PNG, JPEG and WEBP are supported"))
    if width > max_width or height > max_height:
        issues.append(ValidationIssue(problem=f"image is {width}x{height}, exceeding the {max_width}x{max_height} limit"))
    if width <= 0 or height <= 0:
        issues.append(ValidationIssue(problem="image has invalid (non-positive) dimensions"))

    return ValidationResult(valid=not issues, issues=issues), _SUPPORTED_PIL_FORMATS.get(fmt), (width, height)


def validate_safe_to_decode(data: bytes, *, max_pixels: int = 64_000_000) -> ValidationResult:
    """A lightweight pre-check against decompression bombs: refuses to even attempt a full decode of an image
    whose declared dimensions imply an unreasonable pixel count, before Pillow allocates anything for it."""
    try:
        import io

        from PIL import Image

        with Image.open(io.BytesIO(data)) as img:
            w, h = img.size
    except Exception as exc:  # noqa: BLE001
        return ValidationResult(valid=False, issues=[ValidationIssue(problem=f"not a valid image: {exc}")])
    if w * h > max_pixels:
        return ValidationResult(valid=False, issues=[ValidationIssue(problem=f"image declares {w}x{h} pixels, exceeding the safety limit")])
    return ValidationResult(valid=True)
