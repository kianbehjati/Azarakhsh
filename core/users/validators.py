import re

from .exceptions import NonValidNationalId
from .exceptions import NonValidPhoneNumber

# Accepts E.164 (+989...), 00989..., local (09...), and bare (9...) formats.
IRANIAN_MOBILE_PATTERN = re.compile(r"^(?:\+98|0098|0)?9\d{9}$")
PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
MIN_NATIONAL_ID_LENGTH = 8
NATIONAL_ID_LENGTH = 10
CHECKSUM_MODULUS = 11
CHECKSUM_THRESHOLD = 2


def _normalize_digits(value: str) -> str:
    return value.translate(PERSIAN_DIGITS)


def validate_iranian_mobile_number(value: str) -> None:
    normalized = _normalize_digits(str(value))
    if not IRANIAN_MOBILE_PATTERN.fullmatch(normalized):
        raise NonValidPhoneNumber


def validate_iranian_national_id(value: str) -> None:
    code = _normalize_digits(str(value))
    if (
        not code.isdigit()
        or not MIN_NATIONAL_ID_LENGTH <= len(code) <= NATIONAL_ID_LENGTH
    ):
        raise NonValidNationalId
    code = code.zfill(NATIONAL_ID_LENGTH)
    if len(set(code)) == 1 or int(code[3:-1]) == 0:
        raise NonValidNationalId

    weighted_sum = sum(int(code[i]) * (NATIONAL_ID_LENGTH - i) for i in range(9))
    remainder = weighted_sum % CHECKSUM_MODULUS
    expected_check_digit = (
        remainder if remainder < CHECKSUM_THRESHOLD else CHECKSUM_MODULUS - remainder
    )
    if int(code[-1]) != expected_check_digit:
        raise NonValidNationalId
