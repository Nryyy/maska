"""mask / unmask: replace personal data with labels like <PERSON_1> and put it back."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from maska.entity import Entity
from maska.labels import LABEL_RE, LabelAllocator, canonical_label, labels_in, normalize_label
from maska.languages import DEFAULT_LANGUAGE, Language, get_language
from maska.persons import PersonClusters
from maska.pipeline import default_recognizers
from maska.recognizers import Recognizer
from maska.resolver import DEFAULT_THRESHOLD, resolve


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


class Masker:
    def __init__(
        self,
        recognizers: Sequence[Recognizer] | None = None,
        *,
        lang: str | Language = DEFAULT_LANGUAGE,
        countries: Iterable[str] | None = None,
        threshold: float = DEFAULT_THRESHOLD,
        thresholds: Mapping[str, float] | None = None,
        merge_inflections: bool = True,
        ner: bool | None = None,
    ) -> None:
        """
        lang: language of the texts (ISO 639-1, e.g. "uk"); see
            `maska.languages.available_languages()`. Decides the name and address
            recognizers, the NER model and how inflected names are merged.
        countries: country-specific recognizers (phones, national IDs). Defaults to the
            language's own, e.g. ["UA"] for Ukrainian.
        recognizers: replaces the built-in recognizers altogether (lang and countries
            then only affect name merging).
        ner: None turns spaCy on when the language's model is installed.
        merge_inflections: give «Іваненка» and «Іваненку» the same label. The mapping
            then keeps the first form seen, so unmask(mask(x)) restores that form.
        """
        self.language = get_language(lang) if isinstance(lang, str) else lang
        self.recognizers = (
            list(recognizers)
            if recognizers is not None
            else default_recognizers(self.language, countries, ner)
        )
        self.threshold = threshold
        self.thresholds = dict(thresholds or {})
        self.merge_inflections = merge_inflections

    @property
    def lang(self) -> str:
        return self.language.code

    def find(self, text: str) -> list[Entity]:
        raw: list[Entity] = []
        for rec in self.recognizers:
            raw.extend(rec.find(text))
        return resolve(raw, self.threshold, self.thresholds)

    def mask(self, text: str) -> MaskResult:
        entities = self.find(text)
        labels = self._assign_labels(text, entities)
        mapping: dict[str, str] = {}
        for ent, label in zip(entities, labels, strict=True):
            mapping.setdefault(label, ent.text_in(text))
        return MaskResult(
            _substitute(text, entities, labels), mapping, entities, labels, self.language.code
        )

    def _assign_labels(self, text: str, entities: Sequence[Entity]) -> list[str]:
        """One label per entity: the same value, or the same person, gets the same label."""
        allocator = LabelAllocator(text)
        persons = PersonClusters(self.language.lemmas, self.language.name_lemmas)
        exact: dict[tuple[str, str], str] = {}
        labels: list[str] = []
        for ent in entities:
            surface = ent.text_in(text)
            label = exact.get((ent.type, surface))
            if label is None and ent.type == "PERSON" and self.merge_inflections:
                mention, label = persons.find(surface)
                if label is None:
                    label = allocator.new(ent.type)
                    persons.add(mention, label)
            if label is None:
                label = allocator.new(ent.type)
            exact[(ent.type, surface)] = label
            labels.append(label)
        return labels

    @staticmethod
    def unmask(text: str, mapping: Mapping[str, str]) -> UnmaskResult:
        """Put values back. Labels missing from `mapping` stay as they are and are listed."""
        table = {normalize_label(label): value for label, value in mapping.items()}
        unknown: list[str] = []

        def replace(m: re.Match[str]) -> str:
            label = canonical_label(*m.groups())
            if label in table:
                return table[label]
            if m.group(0) not in unknown:
                unknown.append(m.group(0))
            return m.group(0)

        return UnmaskResult(LABEL_RE.sub(replace, text), unknown)


def _substitute(text: str, entities: Sequence[Entity], labels: Sequence[str]) -> str:
    parts, pos = [], 0
    for ent, label in zip(entities, labels, strict=True):
        parts.append(text[pos : ent.start])
        parts.append(label)
        pos = ent.end
    parts.append(text[pos:])
    return "".join(parts)


def mask(text: str, masker: Masker | None = None) -> MaskResult:
    return (masker or Masker()).mask(text)


def unmask(text: str, mapping: Mapping[str, str]) -> UnmaskResult:
    return Masker.unmask(text, mapping)


__all__: Iterable[str] = [
    "LABEL_RE",
    "MaskResult",
    "Masker",
    "UnmaskResult",
    "labels_in",
    "mask",
    "unmask",
]
