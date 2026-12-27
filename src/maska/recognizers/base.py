from __future__ import annotations

import re
from typing import Protocol, runtime_checkable

from maska.entity import Entity


@runtime_checkable
class Recognizer(Protocol):
    """Anything with `find(text) -> list[Entity]` is a recognizer."""

    def find(self, text: str) -> list[Entity]: ...


def has_context(text: str, start: int, words: tuple[str, ...], window: int = 40) -> bool:
    """True if one of `words` occurs in the `window` characters before `start`."""
    before = text[max(0, start - window) : start].lower()
    return any(w in before for w in words)


class RegexRecognizer:
    """Regex match + optional validator. Subclasses set `pattern`, `type`, `score`."""

    type: str = ""
    score: float = 0.5
    pattern: re.Pattern[str]

    def find(self, text: str) -> list[Entity]:
        found = []
        for m in self.pattern.finditer(text):
            start, end = m.span()
            score = self.validate(m.group(0), text, start)
            if score is not None and score > 0:
                found.append(Entity(start, end, self.type, score, type(self).__name__))
        return found

    def validate(self, value: str, text: str, start: int) -> float | None:
        """Return a score for the match, or None to drop it."""
        return self.score
