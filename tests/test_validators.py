"""Tests for import_tools.validators."""

from import_tools.validators import (
    ValidationError,
    ValidationResult,
    validate_email,
    validate_in,
    validate_length,
    validate_pattern,
    validate_range,
    validate_record,
    validate_required,
)

# ---- ValidationError --------------------------------------------------------


class TestValidationError:
    def test_attributes(self):
        err = ValidationError("email", "bad email", code="format")
        assert err.field == "email"
        assert err.message == "bad email"
        assert err.code == "format"

    def test_repr(self):
        err = ValidationError("f", "m")
        assert "ValidationError" in repr(err)
        assert "f" in repr(err)

    def test_to_dict(self):
        err = ValidationError("age", "too young", code="range")
        d = err.to_dict()
        assert d == {"field": "age", "message": "too young", "code": "range"}

    def test_default_code(self):
        err = ValidationError("x", "y")
        assert err.code == "invalid"


# ---- ValidationResult ------------------------------------------------------


class TestValidationResult:
    def test_initially_valid(self):
        vr = ValidationResult()
        assert vr.is_valid is True
        assert vr.errors == []

    def test_add_error_makes_invalid(self):
        vr = ValidationResult()
        vr.add_error("f", "m")
        assert vr.is_valid is False
        assert len(vr.errors) == 1

    def test_multiple_errors(self):
        vr = ValidationResult()
        vr.add_error("a", "m1")
        vr.add_error("b", "m2")
        assert len(vr.errors) == 2

    def test_to_dict_valid(self):
        vr = ValidationResult()
        d = vr.to_dict()
        assert d == {"is_valid": True, "errors": []}

    def test_to_dict_invalid(self):
        vr = ValidationResult()
        vr.add_error("f", "m", code="required")
        d = vr.to_dict()
        assert d["is_valid"] is False
        assert len(d["errors"]) == 1
        assert d["errors"][0]["code"] == "required"


# ---- Field-level validators -------------------------------------------------


class TestValidateRequired:
    def test_none_is_invalid(self):
        assert validate_required(None) is False

    def test_empty_string_is_invalid(self):
        assert validate_required("") is False

    def test_whitespace_only_is_invalid(self):
        assert validate_required("   ") is False

    def test_zero_is_valid(self):
        assert validate_required(0) is True

    def test_nonempty_string_is_valid(self):
        assert validate_required("hello") is True

    def test_false_is_valid(self):
        assert validate_required(False) is True

    def test_list_is_valid(self):
        assert validate_required([]) is True


class TestValidateEmail:
    def test_valid(self):
        assert validate_email("user@example.com") is True

    def test_invalid_no_at(self):
        assert validate_email("invalid") is False

    def test_strips_whitespace(self):
        assert validate_email("  user@example.com  ") is True


class TestValidateRange:
    def test_within_range(self):
        assert validate_range(5, min_val=1, max_val=10) is True

    def test_below_min(self):
        assert validate_range(0, min_val=1) is False

    def test_above_max(self):
        assert validate_range(11, max_val=10) is False

    def test_at_boundaries(self):
        assert validate_range(1, min_val=1, max_val=10) is True
        assert validate_range(10, min_val=1, max_val=10) is True

    def test_no_bounds(self):
        assert validate_range(999) is True

    def test_only_min(self):
        assert validate_range(5, min_val=3) is True

    def test_only_max(self):
        assert validate_range(5, max_val=10) is True


class TestValidateLength:
    def test_valid_length(self):
        assert validate_length("hello", min_len=1, max_len=10) is True

    def test_too_short(self):
        assert validate_length("hi", min_len=3) is False

    def test_too_long(self):
        assert validate_length("hello world", max_len=5) is False

    def test_exact_min(self):
        assert validate_length("abc", min_len=3) is True

    def test_exact_max(self):
        assert validate_length("abcde", max_len=5) is True

    def test_no_max(self):
        assert validate_length("a" * 1000, min_len=1) is True

    def test_default_min_zero(self):
        assert validate_length("") is True


class TestValidatePattern:
    def test_match(self):
        assert validate_pattern("abc123", r"[a-z]+\d+") is True

    def test_no_match(self):
        assert validate_pattern("abc", r"\d+") is False

    def test_full_match_required(self):
        assert validate_pattern("abc123xyz", r"[a-z]+\d+") is False


class TestValidateIn:
    def test_in_choices(self):
        assert validate_in("a", ["a", "b", "c"]) is True

    def test_not_in_choices(self):
        assert validate_in("d", ["a", "b", "c"]) is False

    def test_numeric_choices(self):
        assert validate_in(1, [1, 2, 3]) is True


# ---- Schema-based validation ------------------------------------------------


class TestValidateRecord:
    def test_valid_record(self):
        schema = {
            "name": {"required": True, "type": "str"},
            "age": {"required": True, "type": "int", "min": 0, "max": 150},
        }
        result = validate_record({"name": "Alice", "age": 30}, schema)
        assert result.is_valid is True

    def test_missing_required_field(self):
        schema = {"name": {"required": True}}
        result = validate_record({}, schema)
        assert result.is_valid is False
        assert result.errors[0].code == "required"

    def test_wrong_type(self):
        schema = {"age": {"type": "int"}}
        result = validate_record({"age": "thirty"}, schema)
        assert result.is_valid is False
        assert result.errors[0].code == "type"

    def test_out_of_range(self):
        schema = {"score": {"type": "float", "min": 0.0, "max": 100.0}}
        result = validate_record({"score": 150.0}, schema)
        assert result.is_valid is False
        assert result.errors[0].code == "range"

    def test_string_length_violation(self):
        schema = {"code": {"type": "str", "min_length": 3, "max_length": 5}}
        result = validate_record({"code": "AB"}, schema)
        assert result.is_valid is False
        assert result.errors[0].code == "length"

    def test_pattern_violation(self):
        schema = {"zip": {"type": "str", "pattern": r"\d{5}"}}
        result = validate_record({"zip": "ABCDE"}, schema)
        assert result.is_valid is False
        assert result.errors[0].code == "pattern"

    def test_choice_violation(self):
        schema = {"status": {"choices": ["active", "inactive"]}}
        result = validate_record({"status": "pending"}, schema)
        assert result.is_valid is False
        assert result.errors[0].code == "choice"

    def test_none_value_skipped_when_not_required(self):
        schema = {"nickname": {"type": "str"}}
        result = validate_record({"nickname": None}, schema)
        assert result.is_valid is True

    def test_empty_string_required(self):
        schema = {"name": {"required": True}}
        result = validate_record({"name": ""}, schema)
        assert result.is_valid is False

    def test_multiple_errors(self):
        schema = {
            "name": {"required": True},
            "age": {"required": True},
        }
        result = validate_record({}, schema)
        assert len(result.errors) == 2

    def test_bool_type_check(self):
        schema = {"active": {"type": "bool"}}
        result = validate_record({"active": True}, schema)
        assert result.is_valid is True

    def test_bool_not_treated_as_int_for_range(self):
        schema = {"flag": {"type": "bool"}}
        result = validate_record({"flag": "yes"}, schema)
        assert result.is_valid is False
        assert result.errors[0].code == "type"

    def test_choices_with_valid_value(self):
        schema = {"color": {"choices": ["red", "green", "blue"]}}
        result = validate_record({"color": "red"}, schema)
        assert result.is_valid is True

    def test_int_range_check(self):
        schema = {"count": {"type": "int", "min": 1}}
        result = validate_record({"count": 0}, schema)
        assert result.is_valid is False
        assert result.errors[0].code == "range"

    def test_pattern_with_valid_string(self):
        schema = {"zip": {"type": "str", "pattern": r"\d{5}"}}
        result = validate_record({"zip": "12345"}, schema)
        assert result.is_valid is True
