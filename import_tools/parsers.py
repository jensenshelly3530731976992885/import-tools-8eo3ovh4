"""File parsers for CSV, JSON, and JSON-Lines import sources."""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict, List, Optional, Sequence


def parse_csv(
    source: str,
    *,
    delimiter: str = ",",
    has_header: bool = True,
    columns: Optional[Sequence[str]] = None,
) -> List[Dict[str, Any]]:
    """Parse CSV text and return a list of row dicts.

    Parameters
    ----------
    source:
        Raw CSV text.
    delimiter:
        Column delimiter (default ``,``).
    has_header:
        Whether the first row is a header.  Ignored when *columns* is given.
    columns:
        Explicit column names.  If provided, *has_header* is ignored and the
        first row is treated as data.
    """
    reader = csv.reader(io.StringIO(source), delimiter=delimiter)
    rows: List[Dict[str, Any]] = []

    if columns is not None:
        header = list(columns)
    elif has_header:
        try:
            header = next(reader)
        except StopIteration:
            return []
    else:
        try:
            first = next(reader)
        except StopIteration:
            return []
        header = [f"col_{i}" for i in range(len(first))]
        rows.append(dict(zip(header, first)))

    for row in reader:
        if not any(row):
            continue
        rows.append(dict(zip(header, row)))
    return rows


def parse_json(source: str) -> List[Dict[str, Any]]:
    """Parse a JSON string.

    Accepts either a JSON array of objects or a single object (returned as a
    one-element list).  Raises ``ValueError`` on invalid JSON.
    """
    try:
        data = json.loads(source)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc

    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    raise ValueError(f"Unsupported JSON root type: {type(data).__name__}")


def parse_jsonlines(source: str) -> List[Dict[str, Any]]:
    """Parse newline-delimited JSON (JSON Lines).

    Blank lines are silently skipped.  Raises ``ValueError`` on the first
    unparseable line.
    """
    records: List[Dict[str, Any]] = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {lineno}: {exc}") from exc
        if not isinstance(obj, dict):
            raise ValueError(f"Line {lineno}: expected object, got {type(obj).__name__}")
        records.append(obj)
    return records


def detect_format(source: str) -> str:
    """Heuristically detect whether *source* is CSV, JSON, or JSON Lines.

    Returns one of ``"csv"``, ``"json"``, or ``"jsonlines"``.
    """
    stripped = source.strip()
    if stripped.startswith("[") or stripped.startswith("{"):
        if "\n" in stripped and not stripped.startswith("["):
            return "jsonlines"
        return "json"
    return "csv"


def auto_parse(source: str) -> List[Dict[str, Any]]:
    """Detect the format of *source* and parse it accordingly."""
    fmt = detect_format(source)
    if fmt == "json":
        return parse_json(source)
    if fmt == "jsonlines":
        return parse_jsonlines(source)
    return parse_csv(source)
