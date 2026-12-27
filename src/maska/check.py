"""Check what an LLM did with the labels it was given."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from maska.labels import EXACT_LABEL_RE, LABEL_RE, canonical_label, labels_in

# Things that look like a label the model rewrote: [PERSON_1], {PERSON_1}, PERSON_1, PERSON 1.
_LOOSE_RE = re.compile(r"[\[{(]?\b([A-Z]{3,})[_ ](\d+)\b[\]})]?")


@dataclass
class LabelReport:
    kept: list[str] = field(default_factory=list)  # labels sent and returned verbatim
    dropped: list[str] = field(default_factory=list)  # sent, absent from the response
    unknown: list[str] = field(default_factory=list)  # in the response, never sent
    reformatted: list[str] = field(default_factory=list)  # «< person_1 >», still restorable
    mangled: list[str] = field(default_factory=list)  # «[PERSON_1]», «PERSON_1»: not restored

    @property
    def ok(self) -> bool:
        return not (self.unknown or self.mangled)


def check_labels(response: str, mapping: Mapping[str, str], sent_text: str = "") -> LabelReport:
    """Compare the labels in an LLM response with the ones that were sent.

    `sent_text` (the masked prompt) narrows "dropped" to labels that were actually
    in the prompt; without it every mapping key counts.
    """
    sent = labels_in(sent_text) if sent_text else list(mapping)
    got = labels_in(response)
    exact = set(EXACT_LABEL_RE.findall(response))
    report = LabelReport()
    report.kept = [lb for lb in got if lb in mapping and lb in exact]
    report.reformatted = [
        m.group(0) for m in LABEL_RE.finditer(response) if m.group(0) not in exact
    ]
    report.unknown = [lb for lb in got if lb not in mapping]
    without_labels = LABEL_RE.sub(" ", response)
    mangled_as: set[str] = set()
    for m in _LOOSE_RE.finditer(without_labels):
        label = canonical_label(m.group(1), m.group(2))
        if label in mapping:
            report.mangled.append(m.group(0))
            mangled_as.add(label)
    report.dropped = [lb for lb in sent if lb not in got and lb not in mangled_as]
    return report
