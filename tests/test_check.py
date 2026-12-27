from maska.check import check_labels

MAPPING = {
    "<PERSON_1>": "Іваненко П.М.",
    "<PERSON_2>": "Петренко О.В.",
    "<EMAIL_1>": "a@example.com",
}
SENT = "<PERSON_1> і <PERSON_2>, <EMAIL_1>"


def test_clean_reply():
    r = check_labels("Лист для <PERSON_1>, копія <PERSON_2> на <EMAIL_1>.", MAPPING, SENT)
    assert r.ok
    assert r.kept == ["<PERSON_1>", "<PERSON_2>", "<EMAIL_1>"]
    assert not (r.dropped or r.unknown or r.reformatted or r.mangled)


def test_problems_are_reported():
    r = check_labels("Для < person_1 >, погодив [PERSON_2], ще <PERSON_9>.", MAPPING, SENT)
    assert not r.ok
    assert r.reformatted == ["< person_1 >"]
    assert r.mangled == ["[PERSON_2]"]
    assert r.unknown == ["<PERSON_9>"]
    assert r.dropped == ["<EMAIL_1>"]


def test_bare_label_is_mangled():
    r = check_labels("Відповідальний PERSON_1.", MAPPING, SENT)
    assert r.mangled == ["PERSON_1"]
