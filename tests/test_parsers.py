"""Tests for import_tools.parsers."""

import pytest

from import_tools.parsers import (
    auto_parse,
    detect_format,
    parse_csv,
    parse_json,
    parse_jsonlines,
)

# ---- parse_csv --------------------------------------------------------------


class TestParseCsv:
    def test_basic_csv_with_header(self):
        data = "name,age\nAlice,30\nBob,25"
        result = parse_csv(data)
        assert len(result) == 2
        assert result[0] == {"name": "Alice", "age": "30"}
        assert result[1] == {"name": "Bob", "age": "25"}

    def test_custom_delimiter(self):
        data = "name;age\nAlice;30"
        result = parse_csv(data, delimiter=";")
        assert result == [{"name": "Alice", "age": "30"}]

    def test_no_header(self):
        data = "Alice,30\nBob,25"
        result = parse_csv(data, has_header=False)
        assert len(result) == 2
        assert result[0] == {"col_0": "Alice", "col_1": "30"}

    def test_explicit_columns(self):
        data = "Alice,30\nBob,25"
        result = parse_csv(data, columns=["first_name", "years"])
        assert result[0] == {"first_name": "Alice", "years": "30"}

    def test_empty_string(self):
        result = parse_csv("")
        assert result == []

    def test_header_only(self):
        result = parse_csv("name,age\n")
        assert result == []

    def test_skips_blank_rows(self):
        data = "name,age\nAlice,30\n,\nBob,25"
        result = parse_csv(data)
        assert len(result) == 2

    def test_empty_no_header(self):
        result = parse_csv("", has_header=False)
        assert result == []

    def test_columns_override_has_header(self):
        data = "name,age\nAlice,30"
        result = parse_csv(data, columns=["a", "b"])
        assert len(result) == 2
        assert result[0] == {"a": "name", "b": "age"}


# ---- parse_json -------------------------------------------------------------


class TestParseJson:
    def test_array_of_objects(self):
        data = '[{"name": "Alice"}, {"name": "Bob"}]'
        result = parse_json(data)
        assert len(result) == 2
        assert result[0]["name"] == "Alice"

    def test_single_object(self):
        data = '{"name": "Alice"}'
        result = parse_json(data)
        assert len(result) == 1
        assert result[0]["name"] == "Alice"

    def test_invalid_json(self):
        with pytest.raises(ValueError, match="Invalid JSON"):
            parse_json("{invalid}")

    def test_unsupported_root_type(self):
        with pytest.raises(ValueError, match="Unsupported JSON root type"):
            parse_json('"just a string"')

    def test_empty_array(self):
        assert parse_json("[]") == []

    def test_nested_objects(self):
        data = '[{"user": {"name": "Alice"}}]'
        result = parse_json(data)
        assert result[0]["user"]["name"] == "Alice"


# ---- parse_jsonlines --------------------------------------------------------


class TestParseJsonlines:
    def test_basic(self):
        data = '{"name": "Alice"}\n{"name": "Bob"}'
        result = parse_jsonlines(data)
        assert len(result) == 2
        assert result[0]["name"] == "Alice"

    def test_blank_lines_skipped(self):
        data = '{"a": 1}\n\n{"b": 2}\n'
        result = parse_jsonlines(data)
        assert len(result) == 2

    def test_invalid_line(self):
        data = '{"a": 1}\nbad json'
        with pytest.raises(ValueError, match="Invalid JSON on line 2"):
            parse_jsonlines(data)

    def test_non_object_line(self):
        data = '{"a": 1}\n[1,2,3]'
        with pytest.raises(ValueError, match="expected object"):
            parse_jsonlines(data)

    def test_empty_input(self):
        assert parse_jsonlines("") == []

    def test_single_line(self):
        result = parse_jsonlines('{"x": 1}')
        assert result == [{"x": 1}]


# ---- detect_format ----------------------------------------------------------


class TestDetectFormat:
    def test_json_array(self):
        assert detect_format('[{"a": 1}]') == "json"

    def test_json_object(self):
        assert detect_format('{"a": 1}') == "json"

    def test_jsonlines(self):
        assert detect_format('{"a": 1}\n{"b": 2}') == "jsonlines"

    def test_csv(self):
        assert detect_format("name,age\nAlice,30") == "csv"

    def test_whitespace_padding(self):
        assert detect_format("  [1,2,3]  ") == "json"


# ---- auto_parse -------------------------------------------------------------


class TestAutoParse:
    def test_auto_csv(self):
        result = auto_parse("name,age\nAlice,30")
        assert result[0]["name"] == "Alice"

    def test_auto_json(self):
        result = auto_parse('[{"name": "Alice"}]')
        assert result[0]["name"] == "Alice"

    def test_auto_jsonlines(self):
        result = auto_parse('{"name": "Alice"}\n{"name": "Bob"}')
        assert len(result) == 2
