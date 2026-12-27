"""Country registry: identifiers whose format depends on the country, not the language.

Adding a country means a module under this package with `CODE` and
`recognizers() -> list[Recognizer]`, and one line in `_COUNTRIES`.
"""

from __future__ import annotations

import importlib

from maska.recognizers.base import Recognizer

# ISO 3166-1 alpha-2 -> module
_COUNTRIES = {
    "UA": "maska.recognizers.countries.ua",
}


class UnsupportedCountryError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(
            f"country {code!r} is not supported; available: {', '.join(available_countries())}"
        )
        self.code = code


def available_countries() -> list[str]:
    return sorted(_COUNTRIES)


def country_recognizers(code: str) -> list[Recognizer]:
    key = code.strip().upper()
    if key not in _COUNTRIES:
        raise UnsupportedCountryError(code)
    return importlib.import_module(_COUNTRIES[key]).recognizers()
