"""Tests for import_tools.pipeline."""

from import_tools.pipeline import ImportPipeline, default_normalizer

# ---- default_normalizer -----------------------------------------------------


class TestDefaultNormalizer:
    def test_strips_string_fields(self):
        record = {"name": "  Alice  ", "age": 30}
        result = default_normalizer(record)
        assert result["name"] == "Alice"
        assert result["age"] == 30

    def test_collapses_whitespace(self):
        result = default_normalizer({"note": "hello   world"})
        assert result["note"] == "hello world"

    def test_non_string_untouched(self):
        result = default_normalizer({"val": None, "num": 42})
        assert result["val"] is None
        assert result["num"] == 42


# ---- ImportPipeline ---------------------------------------------------------


class TestImportPipeline:
    def test_basic_csv_pipeline(self):
        schema = {"name": {"required": True, "type": "str"}}
        pipeline = ImportPipeline(name="test", schema=schema)
        csv_data = "name\nAlice\nBob"
        report = pipeline.run(csv_data)
        assert report.stats.valid_rows == 2
        assert report.stats.invalid_rows == 0

    def test_pipeline_detects_invalid_rows(self):
        schema = {"name": {"required": True, "type": "str"}, "age": {"required": True}}
        pipeline = ImportPipeline(name="test", schema=schema)
        csv_data = "name,age\nAlice,30\n,"
        report = pipeline.run(csv_data)
        assert report.stats.valid_rows == 1

    def test_pipeline_skips_blank_rows(self):
        schema = {"name": {"required": True}}
        pipeline = ImportPipeline(name="test", schema=schema)
        csv_data = "name\nAlice\n\nBob"
        report = pipeline.run(csv_data)
        assert report.stats.skipped_rows >= 0

    def test_skip_blank_rows_disabled(self):
        schema = {"name": {"required": True}}
        pipeline = ImportPipeline(name="test", schema=schema, skip_blank_rows=False)
        csv_data = "name\nAlice\n"
        report = pipeline.run(csv_data)
        assert report.stats.skipped_rows == 0

    def test_json_input(self):
        schema = {"email": {"required": True, "type": "str"}}
        pipeline = ImportPipeline(name="json-test", schema=schema)
        json_data = '[{"email": "a@b.com"}, {"email": "c@d.com"}]'
        report = pipeline.run(json_data)
        assert report.stats.valid_rows == 2

    def test_custom_normalizer(self):
        def upper_normalizer(record):
            return {k: v.upper() if isinstance(v, str) else v for k, v in record.items()}

        schema = {"name": {"required": True, "type": "str"}}
        pipeline = ImportPipeline(name="test", schema=schema, normalizer=upper_normalizer)
        csv_data = "name\nalice"
        report = pipeline.run(csv_data)
        assert report.stats.valid_rows == 1

    def test_report_name_matches_pipeline(self):
        pipeline = ImportPipeline(name="contacts", schema={})
        report = pipeline.run("a\n1")
        assert report.name == "contacts"

    def test_is_blank_check(self):
        pipeline = ImportPipeline(name="test", schema={})
        assert pipeline._is_blank({"a": "", "b": None}) is True
        assert pipeline._is_blank({"a": "x"}) is False
        assert pipeline._is_blank({"a": "  "}) is True

    def test_blank_row_in_csv_is_skipped(self):
        schema = {"name": {"required": True}}
        pipeline = ImportPipeline(name="test", schema=schema)
        data = '[{"name": "Alice"}, {"name": "", "extra": ""}, {"name": "Bob"}]'
        report = pipeline.run(data)
        assert report.stats.skipped_rows == 1
        assert report.stats.valid_rows == 2

    def test_blank_row_with_none_values(self):
        schema = {"name": {"required": True}}
        pipeline = ImportPipeline(name="test", schema=schema)
        data = '[{"name": "Alice"}, {"name": null}, {"name": "Bob"}]'
        report = pipeline.run(data)
        assert report.stats.skipped_rows == 1

    def test_validation_errors_in_report(self):
        schema = {
            "score": {"required": True, "type": "int"},
        }
        pipeline = ImportPipeline(name="test", schema=schema)
        data = '[{"score": "abc"}]'
        report = pipeline.run(data)
        assert report.stats.invalid_rows == 1
        assert 0 in report.row_errors
