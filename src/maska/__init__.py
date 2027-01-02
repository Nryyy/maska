"""Pseudonymization of personal data in text before it goes to an LLM."""

from maska.entity import Entity
from maska.languages import (
    DEFAULT_LANGUAGE,
    MissingLanguageDependencies,
    UnsupportedLanguageError,
    available_languages,
)
from maska.masker import LABEL_RE, Masker, MaskResult, UnmaskResult, labels_in, mask, unmask
from maska.recognizers.countries import UnsupportedCountryError, available_countries
from maska.session import Session

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_LANGUAGE",
    "LABEL_RE",
    "Entity",
    "MaskResult",
    "Masker",
    "MissingLanguageDependencies",
    "Session",
    "UnmaskResult",
    "UnsupportedCountryError",
    "UnsupportedLanguageError",
    "__version__",
    "available_countries",
    "available_languages",
    "labels_in",
    "mask",
    "unmask",
]
