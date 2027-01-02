"""What a language module provides. One instance per language, registered by code."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from maska.recognizers.base import Recognizer


def exact_lemmas(word: str) -> frozenset[str]:
    """Fallback for languages without a lemmatizer: only the word itself, case-folded."""
    return frozenset({word.casefold()})


@dataclass(frozen=True)
class Language:
    """Everything that depends on the language of the text.

    Recognizers that depend on the country (phone formats, national ID numbers)
    live in `maska.recognizers.countries`; `countries` names the ones turned on by
    default for texts in this language.
    """

    code: str  # ISO 639-1, e.g. "uk"
    name: str  # English name, e.g. "Ukrainian"
    recognizers: Callable[[], list[Recognizer]]  # names, addresses and other text patterns
    countries: tuple[str, ...] = ()
    lemmas: Callable[[str], frozenset[str]] = exact_lemmas  # to merge inflected name forms
    # The same for all words of one name together, when they help to read each other
    # (gender and case agreement); None means `lemmas` word by word.
    name_lemmas: Callable[[tuple[str, ...]], tuple[frozenset[str], ...]] | None = None
    spacy_model: str | None = None  # NER model; None means no NER for this language
    ner_labels: Mapping[str, str] = field(default_factory=lambda: {"PER": "PERSON"})
    requires: tuple[str, ...] = ()  # importable modules the language needs
    extra: str = ""  # pip extra that installs them: maska[<extra>]
    sample: str = ""  # short text used to warm the models up
