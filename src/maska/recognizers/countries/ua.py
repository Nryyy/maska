"""Ukraine: phone numbers, РНОКПП (taxpayer number), passports and ID cards.

These depend on the country, not on the language of the text: a Polish letter can
contain a Ukrainian phone number. Context keywords are Ukrainian and English.
"""

from __future__ import annotations

import re

from maska.recognizers.base import Recognizer, RegexRecognizer, has_context

CODE = "UA"

RNOKPP_WEIGHTS = (-1, 5, 7, 9, 4, 6, 10, 5, 7)


def rnokpp_ok(code: str) -> bool:
    """Ukrainian taxpayer number (РНОКПП/ІПН): 10 digits, the last is a check digit."""
    if len(code) != 10 or not code.isdigit():
        return False
    if len(set(code)) == 1:  # 0000000000, 1111111111, ...
        return False
    total = sum(int(d) * w for d, w in zip(code, RNOKPP_WEIGHTS, strict=False))
    return total % 11 % 10 == int(code[9])


def rnokpp_check_digit(first9: str) -> str:
    total = sum(int(d) * w for d, w in zip(first9, RNOKPP_WEIGHTS, strict=True))
    return str(total % 11 % 10)


class PhoneRecognizer(RegexRecognizer):
    """Ukrainian mobile and landline numbers: +380 67 123 45 67, (044) 123-45-67, 0671234567."""

    type = "PHONE"
    pattern = re.compile(
        r"(?<![\w+])"
        r"(?:\+?\s?3\s?8[\s\-]?)?"
        r"(?:\(0\s?\d{2}\)|0\s?\(\d{2}\)|0\s?\d{2})"
        r"[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}"
        r"(?![\w])"
    )
    CONTEXT = ("тел", "моб", "номер", "т.", "дзвон", "phone", "viber", "telegram", "whatsapp")

    def validate(self, value: str, text: str, start: int) -> float | None:
        digits = re.sub(r"\D", "", value)
        if len(digits) not in (10, 12):
            return None
        if len(digits) == 12 and not digits.startswith("380"):
            return None
        if has_context(text, start, self.CONTEXT):
            return 0.95
        formatted = value.startswith("+") or any(c in value for c in " -()")
        return 0.9 if formatted else 0.7


class RnokppRecognizer(RegexRecognizer):
    """РНОКПП (ІПН): 10 digits with a check digit. Without a keyword nearby the score is low."""

    type = "RNOKPP"
    pattern = re.compile(r"(?<![\d\w])\d{10}(?![\d\w])")
    CONTEXT = ("рнокпп", "іпн", "ідентифікаційн", "податков", "інн", "код")

    def validate(self, value: str, text: str, start: int) -> float | None:
        if not rnokpp_ok(value):
            return None
        return 0.95 if has_context(text, start, self.CONTEXT, window=60) else 0.5


class PassportRecognizer(RegexRecognizer):
    """Passport booklet (two letters + 6 digits: АА 123456) and ID card (9 digits).

    Neither has a check digit, so both need a keyword before them. A booklet number
    without one gets a score under the default threshold; a bare 9-digit number is dropped.
    """

    type = "PASSPORT"
    # Latin letters too: they are often typed instead of the Cyrillic look-alikes.
    pattern = re.compile(
        r"(?<![\w\-])"
        r"(?:[А-ЯҐЄІЇA-Z]{2}(?:,?\s?(?:№|номер))?\s?\d{6}|\d{9})"
        r"(?![\w\-]|[.,]\d)"
    )
    WINDOW = 60
    CONTEXT = re.compile(r"паспорт|passport|\b(?:[іi][дd]|айді)[\s\-]?(?:карт|card)")
    SERIES = re.compile(r"\bсері[яїює]")
    # A vehicle's or a building's papers, not a person's.
    TECHNICAL = re.compile(r"тех(?:нічн\w+\s+)?паспорт")

    def validate(self, value: str, text: str, start: int) -> float | None:
        before = text[max(0, start - self.WINDOW) : start].lower()
        before = self.TECHNICAL.sub("", before)
        if self.CONTEXT.search(before):
            return 0.95
        if value.isdigit():
            return None
        return 0.95 if self.SERIES.search(before) else 0.3


def recognizers() -> list[Recognizer]:
    return [PhoneRecognizer(), RnokppRecognizer(), PassportRecognizer()]
