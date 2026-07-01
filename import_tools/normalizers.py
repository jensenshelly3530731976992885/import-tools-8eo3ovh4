"""Data normalization utilities for import pipelines."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from typing import Any


def normalize_whitespace(text: str) -> str:
    """Collapse consecutive whitespace and strip leading/trailing spaces."""
    return re.sub(r"\s+", " ", text).strip()


def normalize_email(email: str) -> str:
    """Lower-case and strip an email address.

    Raises ``ValueError`` for obviously invalid addresses.
    """
    email = email.strip().lower()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise ValueError(f"Invalid email address: {email!r}")
    return email


def normalize_phone(phone: str, country_code: str = "1") -> str:
    """Strip non-digit characters and prepend a country code if missing.

    Returns the phone number in E.164-style format (e.g. ``+12125551234``).
    Raises ``ValueError`` when the resulting digits are too short or too long.
    """
    digits = re.sub(r"\D", "", phone)
    if digits.startswith(country_code) and len(digits) > 10:
        digits = digits[len(country_code) :]
    if not 7 <= len(digits) <= 15:
        raise ValueError(f"Phone number has unexpected length: {phone!r}")
    return f"+{country_code}{digits}"


def normalize_date(value: str, fmt: str = "%Y-%m-%d") -> str:
    """Parse a date string trying several common formats and return *fmt*.

    Supported input formats: ``YYYY-MM-DD``, ``MM/DD/YYYY``, ``DD.MM.YYYY``,
    ``YYYY/MM/DD``, ``Mon DD, YYYY``.
    """
    candidates = [
        "%Y-%m-%d",
        "%m/%d/%Y",
        "%d.%m.%Y",
        "%Y/%m/%d",
        "%b %d, %Y",
        "%B %d, %Y",
    ]
    value = value.strip()
    for candidate in candidates:
        try:
            return datetime.strptime(value, candidate).strftime(fmt)
        except ValueError:
            continue
    raise ValueError(f"Unable to parse date: {value!r}")


def normalize_name(name: str) -> str:
    """Title-case a human name after collapsing whitespace."""
    return normalize_whitespace(name).title()


def normalize_currency(value: str) -> float:
    """Parse a currency string like ``$1,234.56`` to a float.

    Handles optional leading currency symbols (``$``, ``EUR``, etc.) and
    thousand separators.  Raises ``ValueError`` on unparseable input.
    """
    cleaned = re.sub(r"[^\d.\-]", "", value)
    if not cleaned:
        raise ValueError(f"Cannot parse currency value: {value!r}")
    return round(float(cleaned), 2)


def strip_accents(text: str) -> str:
    """Remove combining diacritical marks (accents) from *text*."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def normalize_boolean(value: Any) -> bool:
    """Coerce common truthy / falsy representations to ``bool``.

    Accepted truthy values: ``True``, ``1``, ``"1"``, ``"yes"``, ``"true"``,
    ``"on"``.  Everything else returns ``False``.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value == 1
    if isinstance(value, str):
        return value.strip().lower() in {"1", "yes", "true", "on"}
    return False
