"""Tests for import_tools.reporters."""

import json

from import_tools.reporters import (
    ImportReport,
    ImportStats,
    build_report,
    format_text_report,
)
from import_tools.validators import ValidationResult

# ---- ImportStats ------------------------------------------------------------


class TestImportStats:
    def test_defaults(self):
        stats = ImportStats()
        assert stats.total_rows == 0
        assert stats.valid_rows == 0
        assert stats.invalid_rows == 0
        assert stats.skipped_rows == 0

    def test_success_rate_zero_total(self):
        assert ImportStats().success_rate == 0.0

    def test_success_rate_all_valid(self):
        stats = ImportStats(total_rows=10, valid_rows=10)
        assert stats.success_rate == 100.0

    def test_success_rate_partial(self):
        stats = ImportStats(total_rows=10, valid_rows=7)
        assert stats.success_rate == 70.0

    def test_to_dict(self):
        stats = ImportStats(total_rows=5, valid_rows=3, invalid_rows=1, skipped_rows=1)
        d = stats.to_dict()
        assert d["total_rows"] == 5
        assert d["success_rate"] == 60.0


# ---- ImportReport -----------------------------------------------------------


class TestImportReport:
    def test_record_valid(self):
        r = ImportReport(name="test")
        r.record_valid()
        assert r.stats.total_rows == 1
        assert r.stats.valid_rows == 1

    def test_record_invalid(self):
        r = ImportReport(name="test")
        vr = ValidationResult()
        vr.add_error("f", "m")
        r.record_invalid(0, vr)
        assert r.stats.invalid_rows == 1
        assert 0 in r.row_errors

    def test_record_skipped(self):
        r = ImportReport(name="test")
        r.record_skipped()
        assert r.stats.skipped_rows == 1

    def test_summary(self):
        r = ImportReport(name="contacts")
        r.record_valid()
        r.record_valid()
        vr = ValidationResult()
        vr.add_error("email", "invalid")
        r.record_invalid(2, vr)
        summary = r.summary()
        assert "contacts" in summary
        assert "2/3" in summary

    def test_to_dict(self):
        r = ImportReport(name="test")
        r.record_valid()
        d = r.to_dict()
        assert d["name"] == "test"
        assert d["stats"]["valid_rows"] == 1

    def test_to_json(self):
        r = ImportReport(name="test")
        r.record_valid()
        j = r.to_json()
        parsed = json.loads(j)
        assert parsed["name"] == "test"

    def test_row_errors_keyed_as_strings_in_dict(self):
        r = ImportReport(name="test")
        vr = ValidationResult()
        vr.add_error("x", "y")
        r.record_invalid(42, vr)
        d = r.to_dict()
        assert "42" in d["row_errors"]


# ---- build_report ----------------------------------------------------------


class TestBuildReport:
    def test_all_valid(self):
        results = [ValidationResult(), ValidationResult()]
        report = build_report("test", results)
        assert report.stats.valid_rows == 2
        assert report.stats.invalid_rows == 0

    def test_some_invalid(self):
        valid = ValidationResult()
        invalid = ValidationResult()
        invalid.add_error("f", "m")
        report = build_report("test", [valid, invalid])
        assert report.stats.valid_rows == 1
        assert report.stats.invalid_rows == 1

    def test_skip_indices(self):
        results = [ValidationResult(), ValidationResult(), ValidationResult()]
        report = build_report("test", results, skip_indices=[1])
        assert report.stats.skipped_rows == 1
        assert report.stats.valid_rows == 2

    def test_empty_results(self):
        report = build_report("empty", [])
        assert report.stats.total_rows == 0

    def test_name_propagated(self):
        report = build_report("my-import", [])
        assert report.name == "my-import"


# ---- format_text_report ----------------------------------------------------


class TestFormatTextReport:
    def test_contains_header(self):
        report = build_report("test", [])
        text = format_text_report(report)
        assert "Import Report: test" in text

    def test_contains_stats(self):
        vr = ValidationResult()
        report = build_report("test", [vr])
        text = format_text_report(report)
        assert "Total rows" in text
        assert "Valid" in text

    def test_contains_errors(self):
        vr = ValidationResult()
        vr.add_error("email", "bad", code="format")
        report = build_report("test", [vr])
        text = format_text_report(report)
        assert "Row 0" in text
        assert "email" in text

    def test_no_error_section_when_all_valid(self):
        report = build_report("test", [ValidationResult()])
        text = format_text_report(report)
        assert "Row errors" not in text
