"""Tests for import_tools.normalizers."""

import pytest

from import_tools.normalizers import (
    normalize_boolean,
    normalize_currency,
    normalize_date,
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_whitespace,
    strip_accents,
)

# ---- normalize_whitespace ---------------------------------------------------


class TestNormalizeWhitespace:
    def test_collapses_multiple_spaces(self):
        assert normalize_whitespace("hello   world") == "hello world"

    def test_strips_leading_trailing(self):
        assert normalize_whitespace("  hello  ") == "hello"

    def test_handles_tabs_and_newlines(self):
        assert normalize_whitespace("a\t\nb") == "a b"

    def test_empty_string(self):
        assert normalize_whitespace("") == ""

    def test_only_whitespace(self):
        assert normalize_whitespace("   \t\n  ") == ""

    def test_single_word(self):
        assert normalize_whitespace("hello") == "hello"


# ---- normalize_email --------------------------------------------------------


class TestNormalizeEmail:
    def test_lowercases_and_strips(self):
        assert normalize_email("  User@Example.COM  ") == "user@example.com"

    def test_valid_email(self):
        assert normalize_email("test@test.org") == "test@test.org"

    def test_invalid_email_no_at(self):
        with pytest.raises(ValueError, match="Invalid email"):
            normalize_email("invalid-email")

    def test_invalid_email_no_domain(self):
        with pytest.raises(ValueError, match="Invalid email"):
            normalize_email("user@")

    def test_invalid_email_no_tld(self):
        with pytest.raises(ValueError, match="Invalid email"):
            normalize_email("user@host")

    def test_invalid_email_spaces(self):
        with pytest.raises(ValueError, match="Invalid email"):
            normalize_email("user @host.com")


# ---- normalize_phone --------------------------------------------------------


class TestNormalizePhone:
    def test_strips_formatting(self):
        assert normalize_phone("(212) 555-1234") == "+12125551234"

    def test_already_has_country_code(self):
        assert normalize_phone("+1-212-555-1234") == "+12125551234"

    def test_digits_with_country_code_prefix(self):
        assert normalize_phone("12125551234") == "+12125551234"

    def test_custom_country_code(self):
        assert normalize_phone("449876543210", country_code="44") == "+449876543210"

    def test_too_short(self):
        with pytest.raises(ValueError, match="unexpected length"):
            normalize_phone("123")

    def test_too_long(self):
        with pytest.raises(ValueError, match="unexpected length"):
            normalize_phone("1" * 20)

    def test_seven_digit_local(self):
        assert normalize_phone("555-1234") == "+15551234"


# ---- normalize_date ---------------------------------------------------------


class TestNormalizeDate:
    def test_iso_format(self):
        assert normalize_date("2024-01-15") == "2024-01-15"

    def test_us_format(self):
        assert normalize_date("01/15/2024") == "2024-01-15"

    def test_european_format(self):
        assert normalize_date("15.01.2024") == "2024-01-15"

    def test_slash_iso(self):
        assert normalize_date("2024/01/15") == "2024-01-15"

    def test_month_name_short(self):
        assert normalize_date("Jan 15, 2024") == "2024-01-15"

    def test_month_name_long(self):
        assert normalize_date("January 15, 2024") == "2024-01-15"

    def test_custom_output_format(self):
        assert normalize_date("2024-01-15", fmt="%d/%m/%Y") == "15/01/2024"

    def test_strips_whitespace(self):
        assert normalize_date("  2024-01-15  ") == "2024-01-15"

    def test_invalid_date(self):
        with pytest.raises(ValueError, match="Unable to parse date"):
            normalize_date("not-a-date")


# ---- normalize_name ---------------------------------------------------------


class TestNormalizeName:
    def test_title_case(self):
        assert normalize_name("john doe") == "John Doe"

    def test_collapses_whitespace(self):
        assert normalize_name("  jane   doe  ") == "Jane Doe"

    def test_already_correct(self):
        assert normalize_name("Alice") == "Alice"

    def test_all_upper(self):
        assert normalize_name("JOHN DOE") == "John Doe"


# ---- normalize_currency -----------------------------------------------------


class TestNormalizeCurrency:
    def test_dollar_sign(self):
        assert normalize_currency("$1,234.56") == 1234.56

    def test_plain_number(self):
        assert normalize_currency("42.99") == 42.99

    def test_negative(self):
        assert normalize_currency("-$500.00") == -500.00

    def test_euro_prefix(self):
        assert normalize_currency("EUR 1,000") == 1000.0

    def test_empty_after_strip(self):
        with pytest.raises(ValueError, match="Cannot parse currency"):
            normalize_currency("$$$")

    def test_no_digits(self):
        with pytest.raises(ValueError, match="Cannot parse currency"):
            normalize_currency("abc")

    def test_rounding(self):
        assert normalize_currency("$1.999") == 2.0


# ---- strip_accents ----------------------------------------------------------


class TestStripAccents:
    def test_basic_accents(self):
        assert strip_accents("cafe\u0301") == "cafe"

    def test_precomposed(self):
        assert strip_accents("\u00e9") == "e"

    def test_no_accents(self):
        assert strip_accents("hello") == "hello"

    def test_mixed(self):
        assert strip_accents("na\u00efve") == "naive"


# ---- normalize_boolean ------------------------------------------------------


class TestNormalizeBoolean:
    @pytest.mark.parametrize("val", [True, 1, "1", "yes", "true", "on", "YES", "True", "ON"])
    def test_truthy_values(self, val):
        assert normalize_boolean(val) is True

    @pytest.mark.parametrize("val", [False, 0, "0", "no", "false", "off", "", None, 2, -1])
    def test_falsy_values(self, val):
        assert normalize_boolean(val) is False

    def test_float_one(self):
        assert normalize_boolean(1.0) is True

    def test_float_other(self):
        assert normalize_boolean(2.5) is False

    def test_list_returns_false(self):
        assert normalize_boolean([1]) is False

    def test_whitespace_true(self):
        assert normalize_boolean("  true  ") is True
