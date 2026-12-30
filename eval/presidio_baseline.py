"""Microsoft Presidio as a baseline, configured for the language under test.

Presidio ships no setup for Ukrainian, so this is the most direct fair configuration:
the same spaCy model maska uses for names, and Presidio's own language-neutral
recognizers for e-mail, phone (the language's countries as regions), IBAN and card
numbers. This setup has no РНОКПП, Ukrainian passport, birth-date or street-address
recognizer; Presidio's LOCATION is counted as ADDRESS.

Install with: uv sync --group presidio --group model-uk
"""

from __future__ import annotations

from collections.abc import Callable

TYPE_MAP = {
    "PERSON": "PERSON",
    "EMAIL_ADDRESS": "EMAIL",
    "PHONE_NUMBER": "PHONE",
    "IBAN_CODE": "IBAN",
    "CREDIT_CARD": "CARD",
    "LOCATION": "ADDRESS",
}


def build_analyzer(lang: str, model: str, regions: tuple[str, ...]):
    from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    from presidio_analyzer.predefined_recognizers import (
        CreditCardRecognizer,
        EmailRecognizer,
        IbanRecognizer,
        PhoneRecognizer,
        SpacyRecognizer,
    )

    nlp_engine = NlpEngineProvider(
        nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": lang, "model_name": model}],
            "ner_model_configuration": {
                "model_to_presidio_entity_mapping": {
                    "PER": "PERSON",
                    "LOC": "LOCATION",
                    "ORG": "ORGANIZATION",
                },
                "labels_to_ignore": ["MISC", "ORG"],
            },
        }
    ).create_engine()
    registry = RecognizerRegistry(supported_languages=[lang])
    for rec in (
        SpacyRecognizer(supported_language=lang, supported_entities=["PERSON", "LOCATION"]),
        EmailRecognizer(supported_language=lang),
        PhoneRecognizer(supported_language=lang, supported_regions=regions),
        IbanRecognizer(supported_language=lang),
        CreditCardRecognizer(supported_language=lang),
    ):
        registry.add_recognizer(rec)
    return AnalyzerEngine(nlp_engine=nlp_engine, registry=registry, supported_languages=[lang])


def presidio_predictor(
    lang: str, model: str, regions: tuple[str, ...], threshold: float = 0.4
) -> Callable[[str], list[tuple[int, int, str]]]:
    from maska.entity import Entity
    from maska.resolver import resolve

    analyzer = build_analyzer(lang, model, regions)

    def predict(text: str) -> list[tuple[int, int, str]]:
        results = analyzer.analyze(text=text, language=lang)
        ents = [
            Entity(r.start, r.end, TYPE_MAP[r.entity_type], r.score)
            for r in results
            if r.entity_type in TYPE_MAP and r.end > r.start
        ]
        # Same overlap rule as maska, so only the recognizers differ.
        return [(e.start, e.end, e.type) for e in resolve(ents, threshold)]

    return predict
