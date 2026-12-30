import pytest

from maska import Masker
from maska.languages.uk.address import AddressRecognizer
from maska.languages.uk.names import InitialsNameRecognizer, MorphNameRecognizer
from maska.recognizers import CardRecognizer, EmailRecognizer, IbanRecognizer
from maska.recognizers.countries.ua import PassportRecognizer, PhoneRecognizer, RnokppRecognizer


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


def passports(text, **options):
    """What Masker masks as PASSPORT, so scores and the threshold count too."""
    masker = Masker(ner=False, **options)
    return [e.text_in(text) for e in masker.find(text) if e.type == "PASSPORT"]


@pytest.mark.parametrize(
    "text,expected",
    [
        ("паспорт АА 123456, виданий", "АА 123456"),
        ("Паспорт: КВ482913", "КВ482913"),
        ("паспорт серії АА № 123456.", "АА № 123456"),
        ("паспорт серія АА, номер 123456", "АА, номер 123456"),
        ("документ серії МЕ №123456", "МЕ №123456"),
        ("ПАСПОРТ НА 123456", "НА 123456"),
        ("паспорт AB 123456", "AB 123456"),  # typed with Latin letters
    ],
)
def test_passport_book(text, expected):
    assert passports(text) == [expected]


@pytest.mark.parametrize(
    "text",
    [
        "ID-картка 001234567",
        "id картка № 001234567, видана",
        "ІД-картки № 001234567",
        "номер айді-картки 001234567",
        "паспорт громадянина України № 001234567",
        "passport 001234567",
    ],
)
def test_id_card(text):
    assert passports(text) == ["001234567"]


@pytest.mark.parametrize(
    "text",
    [
        "Замовлення № 123456789 сплачено",
        "серія 123456789",
        "накладна РН 123456",
        "сплатити НА 100000 грн",
        "паспорт, сплатити НА 100000,50 грн",
        "паспорт видано 12.05.2015, орган 8012",
        "паспорт, авто АА 1234 ВВ",
        "паспорт, посвідчення ВХА 123456",
        "свідоцтво про народження серія 1-КГ № 123456",
        "паспорт, рахунок 1234567890123",
        "Технічний паспорт № 123456789",
        "техпаспорт 123456789",
    ],
)
def test_passport_look_alikes(text):
    assert passports(text) == []


def test_passport_without_keyword_is_opt_in():
    text = "Ткаченко, КВ 482913"
    assert passports(text) == []
    assert passports(text, thresholds={"PASSPORT": 0.3}) == ["КВ 482913"]


def test_id_card_without_keyword_is_never_reported():
    assert found(PassportRecognizer(), "число 123456789") == []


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


@pytest.mark.parametrize(
    "text,expected",
    [
        ("ночую в неї на Оболонському просп., 21", "Оболонському просп., 21"),
        (
            "за адресою 02000, м. Київ, Велика Васильківська вул., буд. 72, кв. 41, дім",
            "02000, м. Київ, Велика Васильківська вул., буд. 72, кв. 41",
        ),
        ("У Тихому провулку, 4", "Тихому провулку, 4"),
        ("на Лесі Українки бульв., 26", "Лесі Українки бульв., 26"),
        ("Садова вул., 3, м. Полтава, 36000, далі", "Садова вул., 3, м. Полтава, 36000"),
        ("Олена Садова вул., 3", "Садова вул., 3"),
        ("Контрактова площа, 4", "Контрактова площа, 4"),
    ],
)
def test_address_name_before_street_type(text, expected):
    assert found(AddressRecognizer(), text) == [expected]


@pytest.mark.parametrize(
    "text",
    [
        "Загальна площа 54,3 кв. м",
        "Загальна площа, 120",
        "Орендована площа 1 200 кв. м",
        "Орендована площа 54 м²",
        "Земельна площа 2 га",
        "На площі 5 людей",
        "Наша вулиця, 5 будинків",
        "Живу на Оболонському просп.",
    ],
)
def test_address_name_before_street_type_look_alikes(text):
    assert found(AddressRecognizer(), text) == []


def test_word_before_a_regular_address_is_not_part_of_it():
    text = "Іваненко вул. Шевченка, 17"
    assert found(AddressRecognizer(), text) == ["вул. Шевченка, 17"]


def test_address_after_instrumental_square():
    text = "йти площею Ринок, буд. 5, далі"
    assert found(AddressRecognizer(), text) == ["площею Ринок, буд. 5"]


def persons(text):
    """What Masker masks as PERSON without spaCy, so scores and the threshold count too."""
    return [e.text_in(text) for e in Masker(ner=False).find(text) if e.type == "PERSON"]


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Богдане, ти вже говорив?", "Богдане"),
        ("Квитанцію скинула. Ромо, перекинь", "Ромо"),
        ("Ромо!", "Ромо"),
        ("Марино, глянь", "Марино"),
        ("ну що, Романе, йдемо?", "Романе"),
        ("Дмитре, там треба підпис", "Дмитре"),
        ("Привіт, Дмитре", "Дмитре"),
        ("Привіт, Богдане", "Богдане"),
        ("Дякую, Ромо.", "Ромо"),
        ("Як справи, Марино? Чекаю", "Марино"),
    ],
)
def test_vocative_name_without_context(text, expected):
    assert persons(text) == [expected]


@pytest.mark.parametrize(
    "text",
    [
        # Each of the first five can also be a vocative name in the dictionary.
        "Ніколи, чуєш, ніколи!",
        "Далі, за планом",
        "Люди, увага!",
        "Має, але не дасть",
        "Марку, яку купив",
        "Тому, хто прийде",
        "Слава! Перемога",
        "Надія, віра, любов",
        "Віра, Надія, Любов",
        "Якщо забули, Ніколи не пізно",
        "Привіт, Люди",
        "Спершу звіт, Далі відпустка",
    ],
)
def test_vocative_name_look_alikes(text):
    assert persons(text) == []


def test_vocative_name_needs_punctuation_around_it():
    (with_comma,) = MorphNameRecognizer().find("Богдане, ти де")
    (without,) = MorphNameRecognizer().find("Богдане ти де")
    assert with_comma.score > without.score


@pytest.mark.parametrize(
    "text,expected",
    [
        # The word before the name only ends like «с.», «м.» or «АТ».
        ("Настав час. Дмитре, підпиши", "Дмитре"),
        ("Їдемо разом. Богдане, ти з нами?", "Богдане"),
        ("мій брат Тарас", "Тарас"),
        ("адвокат Іваненко П.М.", "Іваненко П.М."),
    ],
)
def test_name_after_word_ending_like_an_abbreviation(text, expected):
    assert persons(text) == [expected]


@pytest.mark.parametrize(
    "text", ["с. Тарас", "(м. Тарас)", "АТ «Тарас»", "Ощадбанк Тарас", "на вул. Тарас"]
)
def test_name_after_place_or_company_is_not_a_person(text):
    assert persons(text) == []


def birthdates(text):
    """What Masker masks as BIRTHDATE, so overlaps and the threshold count too."""
    return [e.text_in(text) for e in Masker(ner=False).find(text) if e.type == "BIRTHDATE"]


@pytest.mark.parametrize(
    "text,expected",
    [
        ("04.11.1990 р.н.", "04.11.1990"),
        ("04.11.90 р.н", "04.11.90"),
        ("дата народження 04.11.1990.", "04.11.1990"),
        ("1978 р.н.", "1978"),
        ("1978 р. н., Київ", "1978"),
        ("4 листопада 1990 року народження", "4 листопада 1990"),
        ("«04» листопада 1990 р. народження", "«04» листопада 1990"),
        ("народився 4 листопада 1990 року", "4 листопада 1990"),
        ("народилася в м. Київ 04.11.1990", "04.11.1990"),
        ("народжена у Білій Церкві, 4 листопада 1990 року", "4 листопада 1990"),
        ("народилася у 1978 році", "1978"),
        ("рік народження: 1978", "1978"),
        ("Р.н.: 1978", "1978"),
        ("Дата народження: 1990-11-04", "1990-11-04"),
        ("Дата народження (дд.мм.рррр): 04/11/1990", "04/11/1990"),
        ("Дата і місце народження: 04-11-1990, Київ", "04-11-1990"),
        ("ДАТА НАРОДЖЕННЯ:\n04.11.1990", "04.11.1990"),
        ("нар. 04.11.1990", "04.11.1990"),
        # No space before «р.»
        ("1978р.н.", "1978"),
        ("04.11.1990р.н., Київ", "04.11.1990"),
        ("4 листопада 1990року народження", "4 листопада 1990"),
        ("народився 04.11.1990р. у Києві", "04.11.1990"),
        # The birth words belong to the first date only.
        ("1978 р.н., 15.04.2026 підписано", "1978"),
        ("1990 року народження, 15.04.2026 прийнято", "1990"),
    ],
)
def test_birthdate(text, expected):
    assert birthdates(text) == [expected]


@pytest.mark.parametrize(
    "text",
    [
        "договір від 15.04.2026 р.",
        "свідоцтво про народження від 12.05.2015",
        "свідоцтво про народження серія 1-КГ № 123456, видане 12.05.2015",
        "відпустка у зв'язку з народженням дитини з 01.07.2026",
        "народився син, прошу відпустку з 10.08.2026",
        "семінар. 15.04.2026",
        "у 1990 р. н.е.",
        "станом на 2015 р. На підставі",
        "станом на 2015р. На підставі",
        "дата народження 1990рт",
        "2015–2017 р.н.",
        "дата народження 32.13.1990",
        "паспорт видано 12.05.2015, дата народження не вказана",
        "дата народження відсутня, 12.05.2015",
    ],
)
def test_birthdate_look_alikes(text):
    assert birthdates(text) == []


def test_birthdate_roundtrip():
    text = "Іваненко П.М., 04.11.1990 р.н., договір від 15.04.2026"
    result = Masker(ner=False).mask(text)
    assert "<BIRTHDATE_1> р.н." in result.text
    assert "15.04.2026" in result.text
    assert Masker.unmask(result.text, result.mapping).text == text
