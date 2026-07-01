"""Reporting utilities for import pipeline results."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from import_tools.validators import ValidationResult


@dataclass
class ImportStats:
    """Aggregate statistics for a single import run."""

    total_rows: int = 0
    valid_rows: int = 0
    invalid_rows: int = 0
    skipped_rows: int = 0

    @property
    def success_rate(self) -> float:
        if self.total_rows == 0:
            return 0.0
        return round(self.valid_rows / self.total_rows * 100, 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_rows": self.total_rows,
            "valid_rows": self.valid_rows,
            "invalid_rows": self.invalid_rows,
            "skipped_rows": self.skipped_rows,
            "success_rate": self.success_rate,
        }


@dataclass
class ImportReport:
    """Full report for an import run including per-row errors."""

    name: str
    stats: ImportStats = field(default_factory=ImportStats)
    row_errors: Dict[int, List[Dict[str, str]]] = field(default_factory=dict)

    def record_valid(self) -> None:
        self.stats.total_rows += 1
        self.stats.valid_rows += 1

    def record_invalid(self, row_index: int, result: ValidationResult) -> None:
        self.stats.total_rows += 1
        self.stats.invalid_rows += 1
        self.row_errors[row_index] = [e.to_dict() for e in result.errors]

    def record_skipped(self) -> None:
        self.stats.total_rows += 1
        self.stats.skipped_rows += 1

    def summary(self) -> str:
        """One-line human-readable summary."""
        return (
            f"Import '{self.name}': {self.stats.valid_rows}/{self.stats.total_rows} "
            f"rows valid ({self.stats.success_rate}% success rate)"
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "stats": self.stats.to_dict(),
            "row_errors": {str(k): v for k, v in self.row_errors.items()},
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


def build_report(
    name: str,
    results: List[ValidationResult],
    *,
    skip_indices: Optional[List[int]] = None,
) -> ImportReport:
    """Build an :class:`ImportReport` from a list of per-row validation results.

    Parameters
    ----------
    name:
        Descriptive name for the import.
    results:
        One ``ValidationResult`` per data row.
    skip_indices:
        Row indices (0-based) to mark as skipped.
    """
    skip_set = set(skip_indices or [])
    report = ImportReport(name=name)

    for idx, vr in enumerate(results):
        if idx in skip_set:
            report.record_skipped()
        elif vr.is_valid:
            report.record_valid()
        else:
            report.record_invalid(idx, vr)

    return report


def format_text_report(report: ImportReport) -> str:
    """Render a multi-line plain-text report."""
    lines: List[str] = []
    lines.append(f"=== Import Report: {report.name} ===")
    lines.append(f"Total rows : {report.stats.total_rows}")
    lines.append(f"Valid       : {report.stats.valid_rows}")
    lines.append(f"Invalid     : {report.stats.invalid_rows}")
    lines.append(f"Skipped     : {report.stats.skipped_rows}")
    lines.append(f"Success rate: {report.stats.success_rate}%")

    if report.row_errors:
        lines.append("")
        lines.append("Row errors:")
        for row_idx in sorted(report.row_errors):
            for err in report.row_errors[row_idx]:
                lines.append(f"  Row {row_idx}: [{err['code']}] {err['field']} - {err['message']}")

    return "\n".join(lines)
