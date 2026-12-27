from __future__ import annotations

from typing import Any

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


def __getattr__(name: str) -> Any:
    # default_recognizers moved to maska.pipeline after 0.1.0; the old path still works.
    if name == "default_recognizers":
        import warnings

        from maska.pipeline import default_recognizers

        warnings.warn(
            "maska.recognizers.default_recognizers moved to maska.pipeline.default_recognizers",
            DeprecationWarning,
            stacklevel=2,
        )
        return default_recognizers
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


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
