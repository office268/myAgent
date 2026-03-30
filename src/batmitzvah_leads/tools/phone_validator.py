"""Israeli phone number normalization and validation."""

import re
from typing import Optional

try:
    import phonenumbers
    _HAS_PHONENUMBERS = True
except ImportError:
    _HAS_PHONENUMBERS = False

# Israeli mobile prefixes
_IL_MOBILE_RE = re.compile(r"^0(5[0-9]|7[2-9])\d{7}$")
_STRIP_RE = re.compile(r"[\s\-\.\(\)]")


def normalize_israeli_phone(raw: str) -> Optional[str]:
    """
    Normalize an Israeli phone number to E.164 format (+972XXXXXXXXX).
    Returns None if the number is invalid or unrecognizable.

    Examples:
        "054-1234567"  -> "+972541234567"
        "054 123 4567" -> "+972541234567"
        "972541234567" -> "+972541234567"
    """
    if not raw:
        return None

    cleaned = _STRIP_RE.sub("", raw.strip())

    # Remove leading +972 or 972
    if cleaned.startswith("+972"):
        cleaned = "0" + cleaned[4:]
    elif cleaned.startswith("972") and len(cleaned) >= 12:
        cleaned = "0" + cleaned[3:]

    if _HAS_PHONENUMBERS:
        try:
            parsed = phonenumbers.parse(cleaned, "IL")
            if phonenumbers.is_valid_number(parsed):
                return phonenumbers.format_number(
                    parsed, phonenumbers.PhoneNumberFormat.E164
                )
            return None
        except phonenumbers.NumberParseException:
            return None

    # Fallback: regex only
    if _IL_MOBILE_RE.match(cleaned):
        return "+972" + cleaned[1:]
    return None


def is_valid_israeli_phone(raw: str) -> bool:
    return normalize_israeli_phone(raw) is not None
