"""pymorphy3 helpers: name tags and lemmas for Ukrainian words."""

from __future__ import annotations

from functools import lru_cache

import pymorphy3

NAME_TAGS = frozenset({"Name", "Surn", "Patr"})

# Dictionary nouns to ignore: in real texts «Дмитре» is the vocative of «Дмитро».
_SPURIOUS_NOUNS = frozenset({"дмитре"})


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


def _common_parses(word: str) -> list[pymorphy3.analyzer.Parse]:
    """Dictionary parses of the word that are not names."""
    return [
        p
        for p in analyzer().parse(word)
        if p.is_known
        and not NAME_TAGS & set(p.tag.grammemes)
        and p.normal_form not in _SPURIOUS_NOUNS
    ]


@lru_cache(maxsize=50_000)
def has_common_reading(word: str) -> bool:
    """True if some dictionary parse of the word is not a name (e.g. «Віра» = faith)."""
    return bool(_common_parses(word))


@lru_cache(maxsize=50_000)
def is_vocative_name(word: str) -> bool:
    """True if the word is a first name in the vocative and any common reading is vocative too.

    «Богдане» passes; «Ніколи» and «Далі» do not, although both can be a vocative name.
    """
    vocative = any(
        p.is_known and "Name" in p.tag and "voct" in p.tag for p in analyzer().parse(word)
    )
    return vocative and all("voct" in p.tag for p in _common_parses(word))


_Form = tuple[str | None, str | None]  # (gender, case)


def _name_readings(word: str) -> list[tuple[str, _Form]]:
    """(lemma, form) for each way to read the word as one person's name.

    Plural readings are left out: «Валентин» is also the genitive plural of
    «Валентина», but a name in a text is one person.
    """
    return [
        (p.normal_form.lower(), (p.tag.gender, p.tag.case))
        for p in analyzer().parse(word)
        if NAME_TAGS & set(p.tag.grammemes) and p.tag.number != "plur"
    ]


@lru_cache(maxsize=50_000)
def name_lemmas(words: tuple[str, ...]) -> tuple[frozenset[str], ...]:
    """Possible dictionary forms of each word of one name.

    A set rather than one lemma because forms are ambiguous: «Валентина» is the
    genitive of «Валентин» or the nominative of «Валентина». The words of a name agree
    in gender and case, which settles most of it: «Валентина Петренка» is a man,
    «Валентина Петренко» a woman. If that is not enough, the nominative wins.
    """
    readings = [_name_readings(w) for w in words]
    forms = [{form for _, form in r} for r in readings if r]
    shared = set.intersection(*forms) if forms else set()
    if shared:
        readings = [[x for x in r if x[1] in shared] for r in readings]
    return tuple(_lemma_set(w, r) for w, r in zip(words, readings, strict=True))


def _lemma_set(word: str, readings: list[tuple[str, _Form]]) -> frozenset[str]:
    found = {lemma for lemma, _ in readings}
    if len(found) > 1:
        found = {lemma for lemma, (_, case) in readings if case == "nomn"} or found
    if not readings:
        found = {p.normal_form.lower() for p in analyzer().parse(word)}
    if not readings or not is_known(word):
        found.add(word.lower())  # the dictionary form is a guess; keep the word itself too
    return frozenset(found)


def lemmas(word: str) -> frozenset[str]:
    """Possible dictionary forms of a name that is a single word."""
    return name_lemmas((word,))[0]
