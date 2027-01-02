from maska.labels import LabelAllocator, canonical_label, labels_in, normalize_label
from maska.persons import PersonClusters


def test_canonical_and_normalize():
    assert canonical_label("person", "01") == "<PERSON_1>"
    assert normalize_label(" < person_01 > ") == "<PERSON_1>"
    assert normalize_label("not a label") == "not a label"


def test_labels_in_dedups_and_normalizes():
    assert labels_in("<PERSON_1>, <person_1>, <EMAIL_2>") == ["<PERSON_1>", "<EMAIL_2>"]


def test_allocator_skips_labels_in_input():
    alloc = LabelAllocator("уже є <PERSON_1> і <PERSON_3>")
    assert [alloc.new("PERSON") for _ in range(3)] == ["<PERSON_2>", "<PERSON_4>", "<PERSON_5>"]
    assert alloc.new("EMAIL") == "<EMAIL_1>"


def test_person_clusters_match_by_lemmas():
    lemmas = {"петра": {"петро", "петра"}, "петро": {"петро"}, "олена": {"олена"}}
    clusters = PersonClusters(lambda w: frozenset(lemmas.get(w.lower(), {w.lower()})))
    mention, label = clusters.find("Петра")
    assert label is None
    clusters.add(mention, "<PERSON_1>")
    assert clusters.find("Петро")[1] == "<PERSON_1>"
    assert clusters.find("Олена")[1] is None


def test_allocator_reserves_later_texts():
    alloc = LabelAllocator()
    assert alloc.new("PERSON") == "<PERSON_1>"
    alloc.reserve("шаблон <PERSON_2>")
    assert alloc.new("PERSON") == "<PERSON_3>"


def test_allocator_resumes_after_highest_label():
    alloc = LabelAllocator()
    for label in ("<PERSON_4>", "<PERSON_2>"):
        alloc.resume_after(label)
    assert alloc.new("PERSON") == "<PERSON_5>"
    assert alloc.new("EMAIL") == "<EMAIL_1>"
