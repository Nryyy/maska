"""Which mentions of a name count as one person. Two labels for one person are
acceptable when the form is ambiguous; one label for two people is not."""

import pytest


@pytest.mark.parametrize(
    "text",
    [
        "Петренко Валентин і Петренко Валентина",
        "Петренко Валентина і Петренко Валентин",
        "Олександр Коваленко та Олександра Коваленко",
        "Валентин, привіт! Валентина, привіт!",
        "Договір Олександра Коваленка. Олександра Коваленко згодна.",
        "Олександр Коваленко тут. Бачили Олександру Коваленко.",
    ],
)
def test_paired_names_are_different_people(masker, text):
    r = masker.mask(text)
    assert r.labels == ["<PERSON_1>", "<PERSON_2>"]
    assert masker.unmask(r.text, r.mapping).text == text


@pytest.mark.parametrize(
    "text",
    [
        "Договір Валентина Петренка. Валентин Петренко підписав.",
        "Валентин Петренко підписав. Надати Валентину Петренку копію.",
        "Олександра Коваленко згодна. Бачили Олександру Коваленко.",
        "Наказ щодо Олександра Сергійовича Мороза. Олександр Сергійович Мороз згоден.",
        "Петро Бондар підписав. Договір Петра Бондаря.",
    ],
)
def test_inflected_paired_names_still_merge(masker, text):
    r = masker.mask(text)
    assert r.labels == ["<PERSON_1>", "<PERSON_1>"]


def test_ambiguous_form_is_not_guessed_between_two_people(masker):
    """«Валентину» is the dative of «Валентин» and the accusative of «Валентина»."""
    clusters = _clusters(masker, "Валентин", "Валентина")
    mention, label = clusters.find("Валентину")
    assert label is None
    clusters.add(mention, "<PERSON_3>")
    assert clusters.find("Валентином")[1] == "<PERSON_1>"


def test_ambiguous_form_joins_the_only_candidate(masker):
    assert _clusters(masker, "Валентин").find("Валентину")[1] == "<PERSON_1>"


def _clusters(masker, *names):
    from maska.persons import PersonClusters

    clusters = PersonClusters(masker.language.lemmas, masker.language.name_lemmas)
    for i, name in enumerate(names, 1):
        mention, label = clusters.find(name)
        assert label is None
        clusters.add(mention, f"<PERSON_{i}>")
    return clusters
