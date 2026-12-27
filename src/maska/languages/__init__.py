"""Language registry.

Adding a language means adding a package under `maska/languages/<code>/` that
defines `LANGUAGE = Language(...)`, and one line in `_LANGUAGES` below.
"""

from __future__ import annotations

import importlib
import importlib.util
from functools import cache

from maska.languages.base import Language, exact_lemmas

DEFAULT_LANGUAGE = "uk"

# code -> module that defines LANGUAGE. Modules are imported only when used.
_LANGUAGES = {
    "uk": "maska.languages.uk",
}


class UnsupportedLanguageError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(
            f"language {code!r} is not supported; available: {', '.join(available_languages())}"
        )
        self.code = code


class MissingLanguageDependencies(ImportError):
    pass


def available_languages() -> list[str]:
    return sorted(_LANGUAGES)


def normalize(code: str) -> str:
    """«UK», «uk-UA», «uk_UA» -> «uk»."""
    return code.strip().replace("_", "-").split("-")[0].lower()


@cache
def get_language(code: str = DEFAULT_LANGUAGE) -> Language:
    key = normalize(code)
    if key not in _LANGUAGES:
        raise UnsupportedLanguageError(code)
    language: Language = importlib.import_module(_LANGUAGES[key]).LANGUAGE
    missing = [m for m in language.requires if importlib.util.find_spec(m) is None]
    if missing:
        raise MissingLanguageDependencies(
            f"{language.name} needs {', '.join(missing)}: pip install 'maska[{language.extra}]'"
        )
    return language


__all__ = [
    "DEFAULT_LANGUAGE",
    "Language",
    "MissingLanguageDependencies",
    "UnsupportedLanguageError",
    "available_languages",
    "exact_lemmas",
    "get_language",
    "normalize",
]
