"""Precision / recall per entity type on the annotated set of a language.

    uv run python eval/evaluate.py              # Ukrainian, spaCy if the model is installed
    uv run python eval/evaluate.py --lang uk    # sets live in eval/<lang>/dataset.jsonl
    uv run python eval/evaluate.py --no-ner     # without spaCy
    uv run python eval/evaluate.py --presidio   # also Presidio on the same set
    uv run python eval/evaluate.py --errors     # list misses and false positives

Annotations are inline: «Погоджує {{PERSON|Іваненко П.М.}}».
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

EVAL_DIR = Path(__file__).parent


def dataset_path(lang: str = "uk") -> Path:
    return EVAL_DIR / lang / "dataset.jsonl"


MARKUP = re.compile(r"\{\{([A-Z]+)\|(.+?)\}\}", re.S)

Span = tuple[int, int, str]


@dataclass
class Sample:
    id: str
    genre: str
    text: str
    gold: list[Span]


def parse_markup(annotated: str) -> tuple[str, list[Span]]:
    parts, spans, pos, out_len = [], [], 0, 0
    for m in MARKUP.finditer(annotated):
        chunk = annotated[pos : m.start()]
        parts.append(chunk)
        out_len += len(chunk)
        kind, value = m.group(1), m.group(2)
        spans.append((out_len, out_len + len(value), kind))
        parts.append(value)
        out_len += len(value)
        pos = m.end()
    parts.append(annotated[pos:])
    return "".join(parts), spans


def load(path: Path | None = None, lang: str = "uk") -> list[Sample]:
    path = path or dataset_path(lang)
    samples = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            text, gold = parse_markup(row["text"])
            samples.append(Sample(row["id"], row.get("genre", ""), text, gold))
    return samples


@dataclass
class Counts:
    tp: int = 0
    fp: int = 0
    fn: int = 0

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 1.0

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 1.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0


def _overlap(a: Span, b: Span) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def score(
    samples: Iterable[Sample],
    predict: Callable[[str], list[Span]],
    strict: bool = True,
    errors: list[str] | None = None,
) -> dict[str, Counts]:
    """Strict: span and type must match exactly. Lenient: same type and any overlap."""
    counts: dict[str, Counts] = defaultdict(Counts)
    for s in samples:
        pred = predict(s.text)
        same = (lambda g, p: g == p) if strict else (lambda g, p: g[2] == p[2] and _overlap(g, p))
        matched_pred: set[int] = set()
        for g in s.gold:
            hit = next(
                (i for i, p in enumerate(pred) if i not in matched_pred and same(g, p)), None
            )
            if hit is None:
                counts[g[2]].fn += 1
                if errors is not None:
                    errors.append(
                        f"[{s.id}] MISS {g[2]:8} {s.text[g[0] : g[1]]!r}" + _near(pred, g, s.text)
                    )
            else:
                matched_pred.add(hit)
                counts[g[2]].tp += 1
        for i, p in enumerate(pred):
            if i not in matched_pred:
                counts[p[2]].fp += 1
                if errors is not None:
                    errors.append(f"[{s.id}] FP   {p[2]:8} {s.text[p[0] : p[1]]!r}")
    return dict(counts)


def _near(pred: list[Span], g: Span, text: str) -> str:
    near = [p for p in pred if _overlap(p, g)]
    return "" if not near else "  got " + ", ".join(f"{p[2]} {text[p[0] : p[1]]!r}" for p in near)


def total(counts: dict[str, Counts]) -> Counts:
    t = Counts()
    for c in counts.values():
        t.tp, t.fp, t.fn = t.tp + c.tp, t.fp + c.fp, t.fn + c.fn
    return t


def table(title: str, strict: dict[str, Counts], lenient: dict[str, Counts]) -> str:
    types = sorted(set(strict) | set(lenient))
    lines = [
        title,
        f"{'type':10} {'gold':>5} {'P':>7} {'R':>7} {'F1':>7}   {'P~':>7} {'R~':>7} {'F1~':>7}",
    ]
    rows = [(t, strict.get(t, Counts()), lenient.get(t, Counts())) for t in types]
    rows.append(("ALL", total(strict), total(lenient)))
    for name, s, le in rows:
        lines.append(
            f"{name:10} {s.tp + s.fn:5d} {s.precision:7.1%} {s.recall:7.1%} {s.f1:7.1%}   "
            f"{le.precision:7.1%} {le.recall:7.1%} {le.f1:7.1%}"
        )
    return "\n".join(lines)


def maska_predictor(
    lang: str, ner: bool | None, model: str | None = None
) -> Callable[[str], list[Span]]:
    from maska import Masker
    from maska.languages import get_language
    from maska.pipeline import default_recognizers
    from maska.recognizers import SpacyNerRecognizer

    language = get_language(lang)
    recs = default_recognizers(language, ner=False if model else ner)
    if model:
        recs.append(SpacyNerRecognizer(model, language.ner_labels))
    masker = Masker(recs, lang=language)
    return lambda text: [(e.start, e.end, e.type) for e in masker.find(text)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--ner", dest="ner", action="store_true", default=None, help="force spaCy on")
    g.add_argument("--no-ner", dest="ner", action="store_false", help="regex + pymorphy3 only")
    ap.add_argument("--lang", default="uk", help="language code; data in eval/<lang>/")
    ap.add_argument("--model", help="another spaCy model for NER, e.g. uk_core_news_trf")
    ap.add_argument("--presidio", action="store_true", help="also evaluate Microsoft Presidio")
    ap.add_argument("--errors", action="store_true", help="print misses and false positives")
    ap.add_argument("--data", type=Path, help="dataset file (default: eval/<lang>/dataset.jsonl)")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    samples = load(args.data, args.lang)
    n_gold = sum(len(s.gold) for s in samples)
    print(
        f"{len(samples)} fragments, {n_gold} annotated entities "
        f"(P/R/F1: exact span; ~: any overlap of the same type)\n"
    )

    from maska.languages import get_language
    from maska.recognizers import model_available

    language = get_language(args.lang)
    use_ner = model_available(language.spacy_model) if args.ner is None else args.ner
    model = args.model or (language.spacy_model if use_ner else None)
    name = f"maska [{language.code}] ({'spaCy ' + model if model else 'no NER'})"
    systems = [(name, maska_predictor(args.lang, args.ner, args.model))]
    if args.presidio:
        from presidio_baseline import presidio_predictor  # eval/presidio_baseline.py

        systems.append(
            (
                f"Presidio (spaCy {language.spacy_model} + built-in recognizers)",
                presidio_predictor(language.code, language.spacy_model, language.countries),
            )
        )

    for title, predict in systems:
        errs: list[str] = []
        strict = score(samples, predict, strict=True, errors=errs)
        lenient = score(samples, predict, strict=False)
        print(table(title, strict, lenient))
        if args.errors:
            print("\n".join("  " + e for e in errs) or "  no errors")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
