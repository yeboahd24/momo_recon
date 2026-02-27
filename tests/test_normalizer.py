from datetime import date
from app.utils.normalizer import clean_amount, clean_phone, parse_date


class TestCleanAmount:
    def test_plain_number(self):
        assert clean_amount("450.00") == 450.00

    def test_ghs_prefix(self):
        assert clean_amount("GHS 1,200.00") == 1200.00

    def test_commas(self):
        assert clean_amount("1,200") == 1200.0

    def test_negative_returns_positive(self):
        assert clean_amount("-50.00") == 50.00

    def test_integer_string(self):
        assert clean_amount("1200") == 1200.0

    def test_none_returns_zero(self):
        assert clean_amount(None) == 0.0

    def test_empty_string_returns_zero(self):
        assert clean_amount("") == 0.0

    def test_garbage_returns_zero(self):
        assert clean_amount("abc") == 0.0

    def test_numeric_input(self):
        assert clean_amount(450) == 450.0


class TestCleanPhone:
    def test_ten_digit(self):
        assert clean_phone("0241234567") == "0241234567"

    def test_plus_233(self):
        assert clean_phone("+233241234567") == "0241234567"

    def test_233_no_plus(self):
        assert clean_phone("233241234567") == "0241234567"

    def test_with_dashes(self):
        assert clean_phone("024-123-4567") == "0241234567"

    def test_with_spaces(self):
        assert clean_phone("024 123 4567") == "0241234567"

    def test_short_number(self):
        assert clean_phone("12345") == "12345"

    def test_empty(self):
        assert clean_phone("") == ""


class TestParseDate:
    def test_dd_mm_yyyy_slash(self):
        assert parse_date("27/02/2026") == date(2026, 2, 27)

    def test_iso_format(self):
        assert parse_date("2026-02-27") == date(2026, 2, 27)

    def test_month_name(self):
        assert parse_date("Feb 27 2026") == date(2026, 2, 27)

    def test_dd_mm_yyyy_dash(self):
        assert parse_date("27-02-2026") == date(2026, 2, 27)

    def test_invalid_returns_today(self):
        assert parse_date("not-a-date") == date.today()

    def test_none_returns_today(self):
        assert parse_date(None) == date.today()
