from __future__ import annotations

import re

import phonenumbers

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_US_ZIP_RE = re.compile(r"^(\d{5})(?:-?\d{4})?$")


def normalize_email(raw: str | None) -> str:
    if not raw:
        return ""
    value = raw.strip().lower()
    if not _EMAIL_RE.match(value):
        return ""
    return value


def normalize_phone(raw: str | None, region: str = "US") -> str:
    if not raw or not raw.strip():
        return ""
    try:
        parsed = phonenumbers.parse(raw, region)
    except phonenumbers.NumberParseException:
        return ""
    if not phonenumbers.is_valid_number(parsed):
        return ""
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


def normalize_postal(raw: str | None) -> str:
    if not raw:
        return ""
    value = raw.strip().upper().replace(" ", "")
    match = _US_ZIP_RE.match(value)
    if match:
        return match.group(1)
    return value


def normalize_name(raw: str | None) -> str:
    if not raw:
        return ""
    return " ".join(raw.strip().lower().split())
