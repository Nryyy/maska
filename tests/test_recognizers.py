import pytest

from maska.languages.uk.address import AddressRecognizer
from maska.languages.uk.names import InitialsNameRecognizer, MorphNameRecognizer
from maska.recognizers import CardRecognizer, EmailRecognizer, IbanRecognizer
from maska.recognizers.countries.ua import PhoneRecognizer, RnokppRecognizer


def found(rec, text):
    return [text[e.start : e.end] for e in rec.find(text)]


def test_email():
    assert found(EmailRecognizer(), "пишіть на ivanenko@example.com.") == ["ivanenko@example.com"]
    assert found(EmailRecognizer(), "a.b-c+tag@sub.domain.example.com, x") == [
        "a.b-c+tag@sub.domain.example.com"
    ]


@pytest.mark.parametrize(
    "phone",
    [
        "+380 67 123 45 67",
        "+38 (067) 123-45-67",
        "(044) 235-17-60",
        "0671234567",
        "+380631119045",
        "067-318-22-41",
        "+380 (68) 204 11 87",
    ],
)
def test_phone_formats(phone):
    assert found(PhoneRecognizer(), f"тел. {phone}, дякую") == [phone]


def test_phone_rejects_other_numbers():
    rec = PhoneRecognizer()
    assert found(rec, "справа 910/12345/26, сума 1 234 567,89 грн") == []
    assert found(rec, "гаряча лінія 0 800 300 545") == []


def test_iban_plain_and_spaced():
    text = (
        "IBAN UA28 3510 0531 4170 5864 9208 3124 0 в банку, а також UA873005282616751361341252427."
    )
    assert found(IbanRecognizer(), text) == [
        "UA28 3510 0531 4170 5864 9208 3124 0",
        "UA873005282616751361341252427",
    ]


def test_iban_bad_checksum_dropped():
    assert found(IbanRecognizer(), "UA873005282616751361341252428") == []


def test_rnokpp_needs_valid_check_digit():
    rec = RnokppRecognizer()
    assert found(rec, "РНОКПП 3030526017") == ["3030526017"]
    assert found(rec, "РНОКПП 3030526018") == []


def test_rnokpp_context_raises_score():
    rec = RnokppRecognizer()
    (with_kw,) = rec.find("ІПН 3030526017")
    (without,) = rec.find("число 3030526017")
    assert with_kw.score > without.score


def test_card_luhn():
    rec = CardRecognizer()
    assert found(rec, "картка 5555 5555 5555 4444.") == ["5555 5555 5555 4444"]
    assert found(rec, "картка 4149 4993 0000 0003") == []


@pytest.mark.parametrize(
    "text,expected",
    [
        ("вул. Хрещатик, буд. 22, кв. 5", "вул. Хрещатик, буд. 22, кв. 5"),
        (
            "за адресою 01001, м. Київ, вул. Лесі Українки, буд. 12, кв. 34.",
            "01001, м. Київ, вул. Лесі Українки, буд. 12, кв. 34",
        ),
        ("на вул. Січових Стрільців, 37/41 о 14:00", "вул. Січових Стрільців, 37/41"),
        ("вул. Шевченка, 17, м. Полтава, 36000, далі", "вул. Шевченка, 17, м. Полтава, 36000"),
    ],
)
def test_address(text, expected):
    assert found(AddressRecognizer(), text) == [expected]


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Погоджує Іваненко П.М., далі", "Іваненко П.М."),
        ("підпис: П.М. Іваненко", "П.М. Іваненко"),
        ("Іваненко П. М. погодив", "Іваненко П. М."),
    ],
)
def test_initials(text, expected):
    assert expected in found(InitialsNameRecognizer(), text)


def test_morph_full_name():
    assert "Бондаренко Василь Іванович" in found(
        MorphNameRecognizer(), "Директор Бондаренко Василь Іванович наказує"
    )


def test_morph_ignores_street_names():
    assert found(MorphNameRecognizer(), "вул. Шевченка") == []


@pytest.mark.parametrize(
    "text",
    ["провулок Шевченка", "на майдані Шевченка", "площею Шевченка", "набережної Шевченка"],
)
def test_morph_ignores_full_street_words(text):
    # The same street words as the address recognizer: no name right after them.
    assert found(MorphNameRecognizer(), text) == []


def test_address_after_instrumental_square():
    text = "йти площею Ринок, буд. 5, далі"
    assert found(AddressRecognizer(), text) == ["площею Ринок, буд. 5"]
