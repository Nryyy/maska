import itertools

import pytest
from evaluate import load

from maska import Masker, labels_in, unmask

SAMPLES = load()

STAGE1_TEXTS = [
    "Пишіть на ivanenko@example.com або ivanenko@example.com, тел. +380 67 123 45 67.",
    "IBAN UA873005282616751361341252427, РНОКПП 3030526017, картка 5555 5555 5555 4444.",
    "Без персональних даних: сума 15 000 грн, договір № 14/03 від 03.03.2026.",
    "",
    "Телефони: 0671234567; (044) 235-17-60; +38 (093) 771-05-36.",
]


def test_plan_example(masker):
    r = masker.mask("Погоджує Іваненко П.М., ivanenko@example.com")
    assert r.text == "Погоджує <PERSON_1>, <EMAIL_1>"
    assert r.mapping == {"<PERSON_1>": "Іваненко П.М.", "<EMAIL_1>": "ivanenko@example.com"}


def test_same_value_same_label(masker):
    r = masker.mask("ivan@example.com, petro@example.com, ivan@example.com")
    assert r.text == "<EMAIL_1>, <EMAIL_2>, <EMAIL_1>"


@pytest.mark.parametrize("text", STAGE1_TEXTS)
def test_roundtrip_structured(masker, text):
    r = masker.mask(text)
    assert unmask(r.text, r.mapping).text == text


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda s: s.id)
def test_roundtrip_eval_set_exact(sample):
    m = Masker(ner=False, merge_inflections=False)
    r = m.mask(sample.text)
    assert m.unmask(r.text, r.mapping).text == sample.text


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda s: s.id)
def test_roundtrip_eval_set_merged(masker, sample):
    """With inflections merged, only person names may come back in another case form."""
    r = masker.mask(sample.text)
    restored = masker.unmask(r.text, r.mapping)
    assert restored.unknown_labels == []
    expected = sample.text
    for ent, label in reversed(list(zip(r.entities, r.labels, strict=True))):
        expected = expected[: ent.start] + r.mapping[label] + expected[ent.end :]
    assert restored.text == expected
    for ent, label in zip(r.entities, r.labels, strict=True):
        if ent.type != "PERSON":
            assert r.mapping[label] == ent.text_in(sample.text)


def test_no_pii_left_in_masked_text(masker):
    for s in SAMPLES:
        r = masker.mask(s.text)
        for value in r.mapping.values():
            assert value not in r.text


def test_inflections_share_label(masker):
    r = masker.mask(
        "Передати Іваненку П.М. копію; Іваненка П.М. повідомити; Іваненко П.М. підписав."
    )
    assert r.text.count("<PERSON_1>") == 3
    assert len(r.mapping) == 1


def test_initials_and_full_name_stay_apart(masker):
    r = masker.mask("Погодив Іваненко П.М. Також присутній Іваненко Петро.")
    assert set(r.mapping.values()) == {"Іваненко П.М.", "Іваненко Петро"}


def test_word_order_and_case(masker):
    r = masker.mask("Надати Коваленко Олені Петрівні відпустку. Олена Петрівна Коваленко погодила.")
    assert labels_in(r.text) == ["<PERSON_1>"]


def test_different_people_different_labels(masker):
    r = masker.mask("Петренко Іван Семенович і Петренко Ірина Семенівна")
    assert len(r.mapping) == 2


def test_labels_already_in_input_are_skipped(masker):
    text = "Шаблон: <PERSON_1> підписує. Реально підписав Іваненко П.М., email a@example.com"
    r = masker.mask(text)
    assert "<PERSON_1>" not in r.mapping
    assert r.mapping["<PERSON_2>"] == "Іваненко П.М."
    back = masker.unmask(r.text, r.mapping)
    assert back.text == text
    assert back.unknown_labels == ["<PERSON_1>"]


def test_unmask_tolerates_spacing_and_case():
    mapping = {"<PERSON_1>": "Іваненко П.М."}
    assert unmask("Передати < person_1 > копію", mapping).text == "Передати Іваненко П.М. копію"


def test_unmask_reports_unknown_labels():
    r = unmask("<PERSON_1> і <PERSON_7>, <EMAIL_3>, знову <PERSON_7>", {"<PERSON_1>": "Іван"})
    assert r.text == "Іван і <PERSON_7>, <EMAIL_3>, знову <PERSON_7>"
    assert r.unknown_labels == ["<PERSON_7>", "<EMAIL_3>"]


def test_entities_do_not_overlap(masker):
    for s in SAMPLES:
        ents = masker.find(s.text)
        for a, b in itertools.pairwise(ents):
            assert a.end <= b.start


@pytest.mark.ner
def test_ner_finds_short_names(ner_masker):
    r = ner_masker.mask("привіт, це Тарас, скинь Марині номер 0671234567")
    assert {"Тарас", "Марині"} <= set(r.mapping.values())
