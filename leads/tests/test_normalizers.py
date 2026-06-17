import pytest

from leads.normalizers import (
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_postal,
)


class TestNormalizeEmail:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("Avery.Stone@example.com", "avery.stone@example.com"),
            ("  avery@EXAMPLE.com  ", "avery@example.com"),
            ("AVERY@EXAMPLE.COM", "avery@example.com"),
        ],
    )
    def test_lowercases_and_strips(self, raw, expected):
        assert normalize_email(raw) == expected

    @pytest.mark.parametrize(
        "raw",
        ["", None, "   ", "not-an-email", "missing@domain", "@no-local.com", "spaces in@email.com"],
    )
    def test_rejects_invalid(self, raw):
        assert normalize_email(raw) == ""


class TestNormalizePhone:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("(303) 555-0148", "+13035550148"),
            ("303-555-0148", "+13035550148"),
            ("303.555.0148", "+13035550148"),
            ("3035550148", "+13035550148"),
            ("+1 303 555 0148", "+13035550148"),
            ("+1 (303) 555-0148", "+13035550148"),
        ],
    )
    def test_us_formats_normalize_to_e164(self, raw, expected):
        assert normalize_phone(raw) == expected

    @pytest.mark.parametrize("raw", ["", None, "   ", "abc", "555", "not a phone"])
    def test_invalid_returns_empty(self, raw):
        assert normalize_phone(raw) == ""


class TestNormalizePostal:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("80202", "80202"),
            ("80202-1234", "80202"),
            ("802021234", "80202"),
            (" 80202 ", "80202"),
            ("k1a 0b1", "K1A0B1"),
        ],
    )
    def test_strips_and_uppercases(self, raw, expected):
        assert normalize_postal(raw) == expected

    @pytest.mark.parametrize("raw", ["", None])
    def test_empty(self, raw):
        assert normalize_postal(raw) == ""


class TestNormalizeName:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("Avery", "avery"),
            ("  Avery  Stone  ", "avery stone"),
            ("AVERY", "avery"),
        ],
    )
    def test_lowercases_and_collapses_whitespace(self, raw, expected):
        assert normalize_name(raw) == expected

    @pytest.mark.parametrize("raw", ["", None, "   "])
    def test_empty(self, raw):
        assert normalize_name(raw) == ""
