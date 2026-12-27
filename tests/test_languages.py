"""Contract every registered language and country must meet, plus the selection API."""

import pytest

from maska import (
    Masker,
    UnsupportedCountryError,
    UnsupportedLanguageError,
    available_countries,
    available_languages,
)
from maska.entity import Entity
from maska.languages import Language, get_language, normalize
from maska.pipeline import default_recognizers
from maska.recognizers import country_recognizers


@pytest.mark.parametrize("code", available_languages())
def test_language_contract(code):
    lang = get_language(code)
    assert isinstance(lang, Language)
    assert lang.code == code
    assert lang.name and lang.extra
    assert set(lang.countries) <= set(available_countries())
    for rec in lang.recognizers():
        assert isinstance(rec.find(lang.sample), list)
    lemmas = lang.lemmas("Тест" if code == "uk" else "Test")
    assert isinstance(lemmas, frozenset) and lemmas


@pytest.mark.parametrize("code", available_countries())
def test_country_contract(code):
    recs = country_recognizers(code)
    assert recs
    for rec in recs:
        found = rec.find("no data here 123")
        assert all(isinstance(e, Entity) for e in found)


@pytest.mark.parametrize("raw", ["uk", "UK", "uk-UA", "uk_UA", " uk "])
def test_normalize(raw):
    assert normalize(raw) == "uk"


def test_default_language_is_ukrainian():
    assert Masker(ner=False).lang == "uk"


def test_unknown_language():
    with pytest.raises(UnsupportedLanguageError, match="available: uk"):
        Masker(lang="xx")


def test_unknown_country():
    with pytest.raises(UnsupportedCountryError):
        Masker(ner=False, countries=["ZZ"])


def test_countries_can_be_turned_off():
    m = Masker(ner=False, countries=[])
    r = m.mask("тел. +380 67 123 45 67, a@example.com")
    assert "<PHONE_1>" not in r.text
    assert "<EMAIL_1>" in r.text


def test_default_recognizers_accepts_code_or_language():
    by_code = default_recognizers("uk", ner=False)
    by_obj = default_recognizers(get_language("uk"), ner=False)
    assert [type(r) for r in by_code] == [type(r) for r in by_obj]


def test_result_carries_language():
    assert Masker(ner=False).mask("a@example.com").lang == "uk"


def test_core_import_needs_no_language_deps():
    import subprocess
    import sys

    code = "import maska, sys; assert 'pymorphy3' not in sys.modules, 'pymorphy3 imported'"
    subprocess.run([sys.executable, "-c", code], check=True)


def test_missing_language_extra_has_a_clear_message(monkeypatch):
    import importlib.util

    from maska import MissingLanguageDependencies

    real = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name, *a: None if name == "pymorphy3" else real(name, *a),
    )
    get_language.cache_clear()
    try:
        with pytest.raises(MissingLanguageDependencies, match=r"maska\[uk\]"):
            get_language("uk")
    finally:
        monkeypatch.undo()
        get_language.cache_clear()
