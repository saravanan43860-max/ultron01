import io

import pytest
from PIL import Image

from app.services.image_validator import validate_image_bytes, validate_safe_to_decode


def make_image_bytes(fmt="PNG", size=(100, 100)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=(255, 0, 0)).save(buf, format=fmt)
    return buf.getvalue()


def test_valid_png_passes():
    result, fmt, dims = validate_image_bytes(make_image_bytes("PNG"), max_width=2048, max_height=2048, max_file_size_bytes=10_000_000)
    assert result.valid and fmt == "png" and dims == (100, 100)


@pytest.mark.parametrize("pil_format,expected", [("PNG", "png"), ("JPEG", "jpeg"), ("WEBP", "webp")])
def test_all_supported_formats_pass(pil_format, expected):
    result, fmt, _dims = validate_image_bytes(make_image_bytes(pil_format), max_width=2048, max_height=2048, max_file_size_bytes=10_000_000)
    assert result.valid and fmt == expected


def test_empty_bytes_rejected():
    result, fmt, dims = validate_image_bytes(b"", max_width=2048, max_height=2048, max_file_size_bytes=10_000_000)
    assert not result.valid and "empty" in result.issues[0].problem and fmt is None and dims is None


def test_garbage_bytes_are_not_a_valid_image():
    result, _fmt, _dims = validate_image_bytes(b"not an image at all", max_width=2048, max_height=2048, max_file_size_bytes=10_000_000)
    assert not result.valid and "not a valid image" in result.issues[0].problem


def test_extension_is_never_trusted_only_real_content():
    """A PNG's bytes are validated by their actual sniffed content, not by any filename - there's no filename here at all."""
    text_disguised_as_image = b"<html>not an image</html>"
    result, fmt, _dims = validate_image_bytes(text_disguised_as_image, max_width=2048, max_height=2048, max_file_size_bytes=10_000_000)
    assert not result.valid and fmt is None


def test_oversized_dimensions_rejected():
    result, _fmt, dims = validate_image_bytes(make_image_bytes("PNG", (3000, 100)), max_width=2048, max_height=2048, max_file_size_bytes=10_000_000)
    assert not result.valid and dims == (3000, 100)
    assert any("exceeding the 2048x2048 limit" in i.problem for i in result.issues)


def test_oversized_file_size_rejected():
    data = make_image_bytes("PNG", (200, 200))
    result, _fmt, _dims = validate_image_bytes(data, max_width=2048, max_height=2048, max_file_size_bytes=10)
    assert not result.valid and any("byte limit" in i.problem for i in result.issues)


def test_safe_to_decode_accepts_normal_image():
    assert validate_safe_to_decode(make_image_bytes("PNG", (500, 500))).valid


def test_safe_to_decode_rejects_declared_decompression_bomb_dimensions():
    # A real 20000x20000 PNG would be enormous to construct; instead confirm the pixel-count math rejects it
    # by using a tiny max_pixels ceiling against a modest real image - the mechanism is what's under test.
    data = make_image_bytes("PNG", (1000, 1000))  # 1,000,000 pixels
    result = validate_safe_to_decode(data, max_pixels=10_000)
    assert not result.valid and "safety limit" in result.issues[0].problem


def test_safe_to_decode_rejects_garbage():
    result = validate_safe_to_decode(b"not an image")
    assert not result.valid
