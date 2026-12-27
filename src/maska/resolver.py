"""Turn raw recognizer output into a set of non-overlapping entities."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from maska.entity import Entity

DEFAULT_THRESHOLD = 0.4


def resolve(
    entities: Iterable[Entity],
    threshold: float = DEFAULT_THRESHOLD,
    thresholds: Mapping[str, float] | None = None,
) -> list[Entity]:
    """Drop low-score entities, then keep the longer one of any two that overlap.

    Ties in length go to the higher score, then to the earlier start.
    Returns entities sorted by position.
    """
    thresholds = thresholds or {}
    kept_candidates = [e for e in entities if e.score >= thresholds.get(e.type, threshold)]
    kept_candidates.sort(key=lambda e: (-e.length, -e.score, e.start))
    chosen: list[Entity] = []
    for e in kept_candidates:
        if not any(e.overlaps(c) for c in chosen):
            chosen.append(e)
    chosen.sort(key=lambda e: e.start)
    return chosen
