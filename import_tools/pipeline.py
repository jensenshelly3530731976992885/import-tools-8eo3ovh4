"""High-level import pipeline that ties parsing, normalization, validation, and
reporting together."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from import_tools.normalizers import normalize_whitespace
from import_tools.parsers import auto_parse
from import_tools.reporters import ImportReport, build_report
from import_tools.validators import Schema, ValidationResult, validate_record

NormalizerFunc = Callable[[Dict[str, Any]], Dict[str, Any]]


def default_normalizer(record: Dict[str, Any]) -> Dict[str, Any]:
    """Strip whitespace from all string fields."""
    return {k: normalize_whitespace(v) if isinstance(v, str) else v for k, v in record.items()}


class ImportPipeline:
    """Declarative import pipeline.

    Usage::

        pipeline = ImportPipeline(
            name="contacts",
            schema={"email": {"required": True, "type": "str"}},
        )
        report = pipeline.run(csv_text)
    """

    def __init__(
        self,
        name: str,
        schema: Schema,
        *,
        normalizer: Optional[NormalizerFunc] = None,
        skip_blank_rows: bool = True,
    ) -> None:
        self.name = name
        self.schema = schema
        self.normalizer = normalizer or default_normalizer
        self.skip_blank_rows = skip_blank_rows

    def _is_blank(self, record: Dict[str, Any]) -> bool:
        return all(v is None or (isinstance(v, str) and v.strip() == "") for v in record.values())

    def run(self, source: str) -> ImportReport:
        """Parse *source*, normalize, validate, and return a report."""
        records = auto_parse(source)
        results: List[ValidationResult] = []
        skip_indices: List[int] = []

        for idx, raw in enumerate(records):
            if self.skip_blank_rows and self._is_blank(raw):
                skip_indices.append(idx)
                results.append(ValidationResult())
                continue
            normalized = self.normalizer(raw)
            result = validate_record(normalized, self.schema)
            results.append(result)

        return build_report(self.name, results, skip_indices=skip_indices)
