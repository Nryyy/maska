import json

import pytest

from maska import Masker

TURN_1 = "Погоджує Іваненко П.М."
TURN_2 = "Передай Ковальчуку Дмитру і Іваненку П.М."
TURN_3 = "Ковальчук Дмитро згоден, Іваненко П.М. теж."
MASKED = [
    "Погоджує <PERSON_1>",
    "Передай <PERSON_2> і <PERSON_1>",
    "<PERSON_2> згоден, <PERSON_1> теж.",
]


def test_labels_are_stable_across_turns(masker):
    session = masker.session()
    assert [session.mask(t).text for t in (TURN_1, TURN_2, TURN_3)] == MASKED
    assert session.mapping == {"<PERSON_1>": "Іваненко П.М.", "<PERSON_2>": "Ковальчуку Дмитру"}


def test_result_has_whole_mapping_but_only_its_own_labels(masker):
    session = masker.session()
    session.mask(TURN_1)
    r = session.mask("Пошта a@example.com")
    assert r.labels == ["<EMAIL_1>"]
    assert r.mapping == {"<PERSON_1>": "Іваненко П.М.", "<EMAIL_1>": "a@example.com"}
    assert session.unmask("<PERSON_1>, <EMAIL_1>").text == "Іваненко П.М., a@example.com"


def test_sessions_are_isolated(masker):
    first, second = masker.session(), masker.session()
    first.mask(TURN_1)
    assert second.mask("Погоджує Бондар О.І.").mapping == {"<PERSON_1>": "Бондар О.І."}
    assert first.mapping == {"<PERSON_1>": "Іваненко П.М."}


def test_resent_and_restored_messages_keep_labels(masker):
    session = masker.session()
    masked = session.mask(TURN_2).text
    before = session.mapping
    assert session.mask(TURN_2).text == masked
    assert session.mask(session.unmask(masked).text).text == masked
    assert session.mapping == before


def test_typed_label_is_never_assigned_later(masker):
    session = masker.session()
    assert session.mask("Шаблон <PERSON_1>").text == "Шаблон <PERSON_1>"
    assert session.mask(TURN_1).text == "Погоджує <PERSON_2>"


def test_typed_known_label_is_restored(masker):
    session = masker.session()
    session.mask(TURN_1)
    masked = session.mask("Хто такий <PERSON_1>?").text
    assert session.unmask(masked).text == "Хто такий Іваненко П.М.?"


def test_mappings_are_copies(masker):
    session = masker.session()
    result = session.mask(TURN_1)
    result.mapping.clear()
    session.mapping.clear()
    assert session.mapping == {"<PERSON_1>": "Іваненко П.М."}


def test_failed_mask_leaves_session_unchanged(monkeypatch):
    masker = Masker(ner=False)
    session = masker.session()
    session.mask(TURN_1)
    with monkeypatch.context() as mp:
        mp.setattr(masker, "find", lambda text: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            session.mask("Шаблон <PERSON_2>")
    assert session.mask("Погоджує Бондар О.І.").text == "Погоджує <PERSON_2>"


def test_without_merging_only_identical_strings_share_a_label():
    session = Masker(ner=False, merge_inflections=False).session()
    session.mask(TURN_1)
    assert session.mask("Передай Іваненку П.М.").text == "Передай <PERSON_2>"
    assert session.mask(TURN_1).text == "Погоджує <PERSON_1>"


# --- resuming ---


@pytest.mark.parametrize("reverse", [False, True])
def test_resume_before_every_turn(masker, reverse):
    mapping, out = {}, []
    for turn in (TURN_1, TURN_2, TURN_3):
        r = masker.session(mapping).mask(turn)
        out.append(r.text)
        mapping = json.loads(json.dumps(r.mapping))
        if reverse:
            mapping = dict(reversed(mapping.items()))
    assert out == MASKED


def test_resume_continues_after_highest_number(masker):
    session = masker.session({"<PERSON_2>": "Іваненко П.М."})
    assert session.mask("Погоджує Бондар О.І.").text == "Погоджує <PERSON_3>"


def test_resume_normalizes_and_keeps_other_types(masker):
    session = masker.session({"< person_1 >": "Іваненко П.М.", "<ORG_1>": "Ромашка"})
    assert session.mapping == {"<PERSON_1>": "Іваненко П.М.", "<ORG_1>": "Ромашка"}
    assert session.unmask("<ORG_1>").text == "Ромашка"


def test_resume_copies_the_callers_mapping(masker):
    mapping = {"<PERSON_1>": "Іваненко П.М."}
    masker.session(mapping).mask("Погоджує Бондар О.І.")
    assert mapping == {"<PERSON_1>": "Іваненко П.М."}


@pytest.mark.parametrize(
    "mapping",
    [
        {"Таємний": "Іваненко П.М."},
        {"<PERSON_1>": "Іваненко П.М.", "<person_01>": "Таємний"},
        {"<PERSON_" + "9" * 5000 + ">": "Таємний"},
    ],
    ids=["not-a-label", "duplicate", "huge-number"],
)
def test_bad_mapping_is_rejected_without_echo(masker, mapping):
    with pytest.raises(ValueError) as e:
        masker.session(mapping)
    assert "Таємний" not in str(e.value) and "Іваненко" not in str(e.value)
