"""pymorphy3 helpers: name tags and lemmas for Ukrainian words."""

from __future__ import annotations

from functools import lru_cache

import pymorphy3

NAME_TAGS = frozenset({"Name", "Surn", "Patr"})


@lru_cache(maxsize=1)
def analyzer() -> pymorphy3.MorphAnalyzer:
    return pymorphy3.MorphAnalyzer(lang="uk")


@lru_cache(maxsize=50_000)
def name_tags(word: str) -> frozenset[str]:
    """Name/Surn/Patr grammemes over all parses of `word`."""
    tags: set[str] = set()
    for p in analyzer().parse(word):
        tags |= NAME_TAGS & set(p.tag.grammemes)
    return frozenset(tags)


@lru_cache(maxsize=50_000)
def has_tag(word: str, tag: str) -> bool:
    """True if some parse of the word has the grammeme, e.g. ADJF (adjective) or gent."""
    return any(tag in p.tag for p in analyzer().parse(word))


@lru_cache(maxsize=50_000)
def is_known(word: str) -> bool:
    return analyzer().word_is_known(word.lower())


@lru_cache(maxsize=50_000)
def has_common_reading(word: str) -> bool:
    """True if some dictionary parse of the word is not a name (e.g. «Віра» = faith)."""
    return any(not NAME_TAGS & set(p.tag.grammemes) and p.is_known for p in analyzer().parse(word))


@lru_cache(maxsize=50_000)
def lemmas(word: str) -> frozenset[str]:
    """Possible dictionary forms of a word, preferring name readings.

    A set rather than one lemma because forms are ambiguous: «Петра» is either
    the genitive of «Петро» or the nominative of «Петра».
    """
    parses = analyzer().parse(word)
    named = [p for p in parses if NAME_TAGS & set(p.tag.grammemes)]
    chosen = named or parses
    forms = {p.normal_form.lower() for p in chosen}
    forms.add(word.lower())
    return frozenset(forms)
