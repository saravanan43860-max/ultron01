"""Validation helpers for data persisted in JSON columns."""
from __future__ import annotations

import json
import math
from typing import Any


class JsonDataError(ValueError):
    """Raised when a value is not JSON-compatible or exceeds its storage limit."""


def _validate_value(value: Any, path: str) -> None:
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise JsonDataError(f"{path} contains a non-finite number.")
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _validate_value(item, f"{path}[{index}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise JsonDataError(f"{path} contains a non-string object key.")
            _validate_value(item, f"{path}.{key}")
        return
    raise JsonDataError(f"{path} contains a value that is not JSON-serializable.")


def validate_json_object(value: Any, *, max_bytes: int, label: str) -> dict[str, Any]:
    """Validate a JSON object strictly and enforce its encoded UTF-8 size."""
    if not isinstance(value, dict):
        raise JsonDataError(f"{label} must be a JSON object.")
    _validate_value(value, label)
    encoded = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    if len(encoded) > max_bytes:
        raise JsonDataError(f"{label} exceeds the {max_bytes}-byte limit.")
    return value
