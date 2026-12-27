from __future__ import annotations

from maska.recognizers.base import Recognizer, RegexRecognizer
from maska.recognizers.common import CardRecognizer, EmailRecognizer, IbanRecognizer
from maska.recognizers.countries import (
    UnsupportedCountryError,
    available_countries,
    country_recognizers,
)
from maska.recognizers.ner import SpacyNerRecognizer, model_available


def common_recognizers() -> list[Recognizer]:
    """Identifiers that look the same in every language."""
    return [EmailRecognizer(), IbanRecognizer(), CardRecognizer()]


__all__ = [
    "CardRecognizer",
    "EmailRecognizer",
    "IbanRecognizer",
    "Recognizer",
    "RegexRecognizer",
    "SpacyNerRecognizer",
    "UnsupportedCountryError",
    "available_countries",
    "common_recognizers",
    "country_recognizers",
    "model_available",
]
