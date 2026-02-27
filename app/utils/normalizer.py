import re
from datetime import date
from dateutil import parser as dateparser


def clean_amount(raw) -> float:
    """Strip currency prefixes, commas, spaces; return absolute float value.

    Handles: 'GHS 1,200.00', '450.0', '1200', '-50.00', None
    """
    cleaned = re.sub(r"[^\d.]", "", str(raw))
    try:
        return abs(float(cleaned))
    except (ValueError, TypeError):
        return 0.0


def clean_phone(raw: str) -> str:
    """Normalize to 10-digit Ghanaian format: 0241234567.

    Handles: '+233241234567', '233241234567', '024-123-4567', '0241234567'
    """
    digits = re.sub(r"\D", "", str(raw))
    if digits.startswith("233") and len(digits) == 12:
        digits = "0" + digits[3:]
    return digits[-10:] if len(digits) >= 10 else digits


def parse_date(raw) -> date:
    """Parse dates with dayfirst=True for Ghanaian formats.

    Handles: '27/02/2026', '2026-02-27', 'Feb 27 2026', '27-02-2026'
    Falls back to today on failure.
    """
    try:
        return dateparser.parse(str(raw), dayfirst=True).date()
    except Exception:
        return date.today()
