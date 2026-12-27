"""Merging inflected mentions of one name: «Іваненка Петра» and «Петро Іваненко»."""

from __future__ import annotations

import itertools
import re
from collections.abc import Callable
from dataclasses import dataclass, field

Lemmatizer = Callable[[str], frozenset[str]]

_NAME_TOKEN = re.compile(r"[^\W\d_](?:[^\W\d_]|['’ʼ\-])*\.?")
_MAX_WORDS = 4  # permutations grow as n!; longer runs are never merged


@dataclass
class PersonMention:
    """A name split into word lemmas and initials, for comparing inflected forms."""

    words: list[frozenset[str]]
    initials: tuple[str, ...]

    @classmethod
    def parse(cls, surface: str, lemmas: Lemmatizer) -> PersonMention:
        words, initials = [], []
        for tok in _NAME_TOKEN.findall(surface):
            if len(tok) == 2 and tok.endswith(".") and tok[0].isupper():
                initials.append(tok[0])
            else:
                words.append(lemmas(tok.rstrip(".")))
        return cls(words, tuple(sorted(initials)))

    def match(self, other: PersonMention) -> list[frozenset[str]] | None:
        """Narrowed lemma sets if both mentions can be the same name, else None.

        Word order may differ («Олена Коваленко» / «Коваленко Олени»), but the
        number of words and the initials must agree: «Іваненко П.М.» and
        «Іваненко Петро» stay apart, they may be different people.
        """
        if self.initials != other.initials or len(self.words) != len(other.words):
            return None
        if not self.words or len(self.words) > _MAX_WORDS:
            return None
        for perm in itertools.permutations(other.words):
            narrowed = [a & b for a, b in zip(self.words, perm, strict=True)]
            if all(narrowed):
                return narrowed
        return None


@dataclass
class PersonClusters:
    """Mentions seen so far in one text, each with the label of its person."""

    lemmas: Lemmatizer
    _clusters: list[tuple[PersonMention, str]] = field(default_factory=list)

    def find(self, surface: str) -> tuple[PersonMention, str | None]:
        """The parsed mention and the label of a person it matches, if any."""
        mention = PersonMention.parse(surface, self.lemmas)
        for cluster, label in self._clusters:
            narrowed = cluster.match(mention)
            if narrowed is not None:
                cluster.words = narrowed  # «Петра» + «Петро» pins the lemma down
                return mention, label
        return mention, None

    def add(self, mention: PersonMention, label: str) -> None:
        self._clusters.append((mention, label))
