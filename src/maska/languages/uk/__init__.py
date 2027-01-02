"""Ukrainian: pymorphy3 for name tags and lemmas, spaCy uk_core_news_lg for NER."""

from __future__ import annotations

from maska.languages.base import Language
from maska.recognizers.base import Recognizer


def _recognizers() -> list[Recognizer]:
    from maska.languages.uk.address import AddressRecognizer
    from maska.languages.uk.birthdate import BirthDateRecognizer
    from maska.languages.uk.names import InitialsNameRecognizer, MorphNameRecognizer

    return [
        AddressRecognizer(),
        BirthDateRecognizer(),
        InitialsNameRecognizer(),
        MorphNameRecognizer(),
    ]


def _lemmas(word: str) -> frozenset[str]:
    from maska.languages.uk.morph import lemmas

    return lemmas(word)


def _name_lemmas(words: tuple[str, ...]) -> tuple[frozenset[str], ...]:
    from maska.languages.uk.morph import name_lemmas

    return name_lemmas(words)


LANGUAGE = Language(
    code="uk",
    name="Ukrainian",
    recognizers=_recognizers,
    countries=("UA",),
    lemmas=_lemmas,
    name_lemmas=_name_lemmas,
    spacy_model="uk_core_news_lg",
    ner_labels={"PER": "PERSON"},
    requires=("pymorphy3", "pymorphy3_dicts_uk"),
    extra="uk",
    sample="Прогрів моделі: Іваненко Петро, вул. Хрещатик, 1.",
)
