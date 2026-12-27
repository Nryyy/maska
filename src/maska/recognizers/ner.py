"""spaCy NER. Needs the `ner` extra and the spaCy model of the language."""

from __future__ import annotations

import importlib.util
from collections.abc import Mapping
from functools import lru_cache

from maska.entity import Entity

_STRIP = " \t\n,.;:!?«»\"'()[]—–-"


def model_available(model: str | None) -> bool:
    return (
        bool(model)
        and importlib.util.find_spec("spacy") is not None
        and importlib.util.find_spec(model) is not None
    )


@lru_cache(maxsize=4)
def _load(model: str):
    import spacy

    # Only the NER pipe is needed; the rest only costs time.
    nlp = spacy.load(model)
    keep = {"tok2vec", "transformer", "ner"}
    disable = [p for p in nlp.pipe_names if p not in keep]
    return spacy.load(model, disable=disable) if disable else nlp


class SpacyNerRecognizer:
    """Maps spaCy entity labels to maska types; by default only persons (PER)."""

    def __init__(
        self, model: str, labels: Mapping[str, str] | None = None, score: float = 0.85
    ) -> None:
        self.model = model
        self.labels = dict(labels or {"PER": "PERSON"})
        self.score = score

    def find(self, text: str) -> list[Entity]:
        doc = _load(self.model)(text)
        found = []
        for ent in doc.ents:
            kind = self.labels.get(ent.label_)
            if not kind:
                continue
            start, end = ent.start_char, ent.end_char
            while start < end and text[start] in _STRIP:
                start += 1
            while end > start and text[end - 1] in _STRIP and text[end - 1] != ".":
                end -= 1
            # Keep the dot only when it closes an initial («Іваненко П.»).
            if (
                end > start
                and text[end - 1] == "."
                and not (end - 2 >= start and text[end - 2].isupper())
            ):
                end -= 1
            if end > start:
                found.append(Entity(start, end, kind, self.score, f"spacy:{self.model}"))
        return found
