"""Which recognizers run for a language: common + country + language, plus spaCy NER.

This sits above both `maska.recognizers` and `maska.languages`, so neither has to
know about the other's registry.
"""

from __future__ import annotations

from collections.abc import Iterable

from maska.languages import Language, get_language
from maska.recognizers import Recognizer, SpacyNerRecognizer, common_recognizers, model_available
from maska.recognizers.countries import country_recognizers


def default_recognizers(
    language: Language | str = "uk",
    countries: Iterable[str] | None = None,
    ner: bool | None = None,
) -> list[Recognizer]:
    """Common + country + language recognizers, plus spaCy NER.

    countries: defaults to the language's own (Ukrainian -> UA); pass e.g. ["UA", "PL"]
        for texts that mix them, or [] for none.
    ner: None turns spaCy on when the language's model is installed.
    """
    lang = get_language(language) if isinstance(language, str) else language
    recs = common_recognizers()
    for code in lang.countries if countries is None else countries:
        recs.extend(country_recognizers(code))
    recs.extend(lang.recognizers())
    if ner is None:
        ner = model_available(lang.spacy_model)
    if ner:
        if not lang.spacy_model:
            raise ValueError(f"no NER model is configured for {lang.name}")
        recs.append(SpacyNerRecognizer(lang.spacy_model, lang.ner_labels))
    return recs


__all__ = ["default_recognizers"]
