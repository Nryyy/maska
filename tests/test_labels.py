import warnings

from maska.labels import LabelAllocator, canonical_label, labels_in, normalize_label
from maska.persons import PersonClusters
from maska.pipeline import default_recognizers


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


def test_default_recognizers_old_path_warns():
    import maska.recognizers as recognizers

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        old = recognizers.default_recognizers
    assert old is default_recognizers
    assert any(issubclass(w.category, DeprecationWarning) for w in caught)
