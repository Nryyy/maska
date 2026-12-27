"""Recognizers that work the same in any language: e-mail, IBAN, payment card."""

from __future__ import annotations

import re

from maska.entity import Entity
from maska.recognizers.base import RegexRecognizer
from maska.recognizers.checksums import IBAN_LENGTHS, iban_ok, luhn_ok


class EmailRecognizer(RegexRecognizer):
    type = "EMAIL"
    score = 0.95
    pattern = re.compile(r"(?<![\w.+\-])[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)*\.[^\W\d_]{2,}(?![\w\-])")


class IbanRecognizer:
    type = "IBAN"
    _candidate = re.compile(r"(?<![A-Za-z0-9])[A-Z]{2}\d{2}(?: ?[A-Z0-9]){11,30}")

    def find(self, text: str) -> list[Entity]:
        found = []
        for m in self._candidate.finditer(text):
            span = self._trim(text, m.start(), m.end())
            if span:
                found.append(Entity(*span, self.type, 0.95, "IbanRecognizer"))
        return found

    @staticmethod
    def _trim(text: str, start: int, end: int) -> tuple[int, int] | None:
        """Cut the candidate to the country's IBAN length; it may have taken a trailing word."""
        raw = text[start:end]
        expected = IBAN_LENGTHS.get(raw[:2])
        lengths = [expected] if expected else range(len(raw.replace(" ", "")), 14, -1)
        for n in lengths:
            count, cut = 0, None
            for i, ch in enumerate(raw):
                if ch != " ":
                    count += 1
                    if count == n:
                        cut = i + 1
                        break
            if cut is None:
                continue
            if cut < len(raw) and raw[cut].isalnum():
                continue
            if iban_ok(raw[:cut]):
                return start, start + cut
        return None


class CardRecognizer(RegexRecognizer):
    """Payment card numbers (13-19 digits, optionally grouped), Luhn-checked."""

    type = "CARD"
    pattern = re.compile(r"(?<![\w])\d(?:[ \-]?\d){12,18}(?![\w])")

    def validate(self, value: str, text: str, start: int) -> float | None:
        digits = re.sub(r"\D", "", value)
        if not 13 <= len(digits) <= 19 or not luhn_ok(digits):
            return None
        if len(set(digits)) == 1:
            return None
        return 0.9
