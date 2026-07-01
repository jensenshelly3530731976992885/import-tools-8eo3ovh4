"""Data validation helpers for import pipelines."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence


class ValidationError:
    """A single validation failure."""

    def __init__(self, field: str, message: str, code: str = "invalid") -> None:
        self.field = field
        self.message = message
        self.code = code

    def __repr__(self) -> str:
        return f"ValidationError(field={self.field!r}, message={self.message!r}, code={self.code!r})"

    def to_dict(self) -> Dict[str, str]:
        return {"field": self.field, "message": self.message, "code": self.code}


class ValidationResult:
    """Accumulates validation errors for a single record."""

    def __init__(self) -> None:
        self.errors: List[ValidationError] = []

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    def add_error(self, field: str, message: str, code: str = "invalid") -> None:
        self.errors.append(ValidationError(field, message, code))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "errors": [e.to_dict() for e in self.errors],
        }


# ---- Field-level validators ------------------------------------------------


def validate_required(value: Any) -> bool:
    """Return ``True`` if *value* is not ``None`` and not an empty string."""
    if value is None:
        return False
    if isinstance(value, str) and value.strip() == "":
        return False
    return True


def validate_email(email: str) -> bool:
    """Basic structural check for an email address."""
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()))


def validate_range(value: float, *, min_val: Optional[float] = None, max_val: Optional[float] = None) -> bool:
    """Check that *value* falls within ``[min_val, max_val]``."""
    if min_val is not None and value < min_val:
        return False
    if max_val is not None and value > max_val:
        return False
    return True


def validate_length(value: str, *, min_len: int = 0, max_len: Optional[int] = None) -> bool:
    """Check string length bounds."""
    if len(value) < min_len:
        return False
    if max_len is not None and len(value) > max_len:
        return False
    return True


def validate_pattern(value: str, pattern: str) -> bool:
    """Check that *value* matches *pattern* (full match)."""
    return bool(re.fullmatch(pattern, value))


def validate_in(value: Any, choices: Sequence[Any]) -> bool:
    """Check that *value* is one of the allowed *choices*."""
    return value in choices


# ---- Schema-based record validation ----------------------------------------


FieldSpec = Dict[str, Any]
Schema = Dict[str, FieldSpec]


def validate_record(record: Dict[str, Any], schema: Schema) -> ValidationResult:
    """Validate *record* against *schema*.

    Each key in *schema* maps to a dict that may contain:

    * ``required`` (bool) -- field must be present and non-empty.
    * ``type`` (str) -- expected Python type name (``"str"``, ``"int"``, ``"float"``).
    * ``min`` / ``max`` (numeric) -- range bounds.
    * ``min_length`` / ``max_length`` (int) -- string length bounds.
    * ``pattern`` (str) -- regex the value must match.
    * ``choices`` (list) -- allowed values.
    """
    result = ValidationResult()

    for field, spec in schema.items():
        value = record.get(field)

        if spec.get("required", False):
            if not validate_required(value):
                result.add_error(field, f"{field} is required", code="required")
                continue

        if value is None:
            continue

        expected_type = spec.get("type")
        if expected_type:
            type_map = {"str": str, "int": int, "float": float, "bool": bool}
            if expected_type in type_map and not isinstance(value, type_map[expected_type]):
                result.add_error(field, f"{field} must be of type {expected_type}", code="type")
                continue

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            min_v = spec.get("min")
            max_v = spec.get("max")
            if min_v is not None or max_v is not None:
                if not validate_range(value, min_val=min_v, max_val=max_v):
                    result.add_error(field, f"{field} out of range", code="range")

        if isinstance(value, str):
            min_l = spec.get("min_length")
            max_l = spec.get("max_length")
            if min_l is not None or max_l is not None:
                if not validate_length(value, min_len=min_l or 0, max_len=max_l):
                    result.add_error(field, f"{field} length out of bounds", code="length")

            pat = spec.get("pattern")
            if pat and not validate_pattern(value, pat):
                result.add_error(field, f"{field} does not match pattern", code="pattern")

        choices = spec.get("choices")
        if choices is not None and not validate_in(value, choices):
            result.add_error(field, f"{field} is not a valid choice", code="choice")

    return result
