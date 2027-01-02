"""One dialog: the same label means the same value in every message."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from maska.entity import Entity
from maska.labels import LabelAllocator
from maska.languages import DEFAULT_LANGUAGE
from maska.persons import PersonClusters

if TYPE_CHECKING:
    from maska.masker import Masker


@dataclass
class MaskResult:
    text: str
    mapping: dict[str, str]
    entities: list[Entity] = field(default_factory=list)
    labels: list[str] = field(default_factory=list)  # label of each entity, same order
    lang: str = DEFAULT_LANGUAGE


@dataclass
class UnmaskResult:
    text: str
    unknown_labels: list[str] = field(default_factory=list)


class Session:
    """The labels of one dialog. Create one per dialog with `Masker.session()`.

    Not thread-safe: mask the messages of a dialog one after another.
    """

    def __init__(self, masker: Masker) -> None:
        self._masker = masker
        self._allocator = LabelAllocator()
        self._persons = PersonClusters(masker.language.lemmas, masker.language.name_lemmas)
        self._exact: dict[tuple[str, str], str] = {}
        self._mapping: dict[str, str] = {}

    @property
    def mapping(self) -> dict[str, str]:
        """Labels and values of the whole dialog (a copy). Contains personal data."""
        return dict(self._mapping)

    def mask(self, text: str) -> MaskResult:
        """Mask one message. The result's mapping covers the whole dialog so far."""
        entities = self._masker.find(text)  # first: if it fails, the session is unchanged
        self._allocator.reserve(text)
        labels = [self._label(ent.type, ent.text_in(text)) for ent in entities]
        return MaskResult(
            _substitute(text, entities, labels), self.mapping, entities, labels, self._masker.lang
        )

    def unmask(self, text: str) -> UnmaskResult:
        return self._masker.unmask(text, self._mapping)

    def _label(self, kind: str, surface: str) -> str:
        label = self._exact.get((kind, surface))
        if label is None and kind == "PERSON" and self._masker.merge_inflections:
            mention, label = self._persons.find(surface)
            if label is None:
                label = self._allocator.new(kind)
                self._persons.add(mention, label)
        if label is None:
            label = self._allocator.new(kind)
        self._exact[(kind, surface)] = label
        self._mapping.setdefault(label, surface)
        return label


def _substitute(text: str, entities: Sequence[Entity], labels: Sequence[str]) -> str:
    parts, pos = [], 0
    for ent, label in zip(entities, labels, strict=True):
        parts.append(text[pos : ent.start])
        parts.append(label)
        pos = ent.end
    parts.append(text[pos:])
    return "".join(parts)
