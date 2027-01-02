"""The label format: <PERSON_1>. One place for how labels look, are found and numbered."""

from __future__ import annotations

import re

# Tolerant on purpose: LLMs sometimes write «< PERSON_1 >» or «<person_1>».
LABEL_RE = re.compile(r"<\s*([A-Za-z]+)_(\d+)\s*>")
# Only the exact form that mask() writes.
EXACT_LABEL_RE = re.compile(r"<[A-Z]+_\d+>")


def canonical_label(kind: str, number: str | int) -> str:
    return f"<{kind.upper()}_{int(number)}>"


def normalize_label(label: str) -> str:
    """«< person_01 >» -> «<PERSON_1>»; anything that is not a label is returned as is."""
    m = LABEL_RE.fullmatch(label.strip())
    return canonical_label(*m.groups()) if m else label


def labels_in(text: str) -> list[str]:
    """Distinct labels in a text, normalized, in order of appearance."""
    seen: dict[str, None] = {}
    for kind, n in LABEL_RE.findall(text):
        seen.setdefault(canonical_label(kind, n), None)
    return list(seen)


class LabelAllocator:
    """Hands out <TYPE_N> labels, skipping the ones already present in the input text."""

    def __init__(self, text: str = "") -> None:
        self._reserved: set[str] = set()
        self._counters: dict[str, int] = {}
        self.reserve(text)

    def reserve(self, text: str) -> None:
        """Never hand out the labels that appear in `text`."""
        self._reserved.update(labels_in(text))

    def resume_after(self, label: str) -> None:
        """Continue numbering this label's type after it, unless already past it."""
        m = EXACT_LABEL_RE.fullmatch(label)
        if m is None:
            raise ValueError("not a label")
        kind, number = label[1:-1].rsplit("_", 1)
        self._counters[kind] = max(self._counters.get(kind, 0), int(number))

    def new(self, kind: str) -> str:
        n = self._counters.get(kind, 0)
        while True:
            n += 1
            label = canonical_label(kind, n)
            if label not in self._reserved:
                self._counters[kind] = n
                return label
