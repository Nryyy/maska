"""Street addresses, with optional postcode and city.

Two word orders: «вул. Хрещатик, буд. 22, кв. 5» and «Оболонський просп., 21».
"""

from __future__ import annotations

import re

from maska.entity import Entity
from maska.languages.uk import morph
from maska.languages.uk.patterns import STREET_KIND, UP

NAME = rf"[{UP}][\w'’ʼ\-]*"
SETTLEMENT = rf"(?:(?i:м|с|смт|сел)\.\s?{NAME}(?:[ \-]{NAME})?)"
# «Хрещатик», «Лесі Українки», «Героїв Майдану», «40-річчя Перемоги», «Т. Шевченка»
STREET_NAME = rf"(?:\d+-?\w*\s)?(?:[{UP}]\.\s?)?{NAME}(?:\s(?:[{UP}]\.\s?)?{NAME}){{0,3}}"
HOUSE = r"(?:,?\s?(?i:буд\.|будинок|б\.|№)?\s?\d{1,4}(?:-?[А-Яа-яA-Za-z](?![\w]))?(?:/\d{1,4})?)"
BLOCK = r"(?:,?\s?(?i:корп\.|корпус)\s?\d{1,3}[А-Яа-я]?)"
FLAT = r"(?:,?\s?(?i:кв\.|квартира|оф\.|офіс|прим\.|приміщення)\s?\d{1,4}[А-Яа-я]?)"
POSTCODE = r"(?<!\d)\d{5}(?!\d)"

_ADDRESS = re.compile(
    rf"(?:(?:{POSTCODE},?\s?)?(?:{SETTLEMENT},?\s?)?)"
    rf"{STREET_KIND}\s?{STREET_NAME}"
    rf"(?P<house>{HOUSE})?{BLOCK}?{FLAT}?"
    rf"(?:,\s?{SETTLEMENT})?(?:,?\s?{POSTCODE})?"
)

# The other order: «Оболонському просп., 21». The house number is required, and morphology
# decides which of the words before the street type are its name.
_AREA = r",?\s?\d[\d\s]*(?:[.,]\d+)?\s?(?i:кв\.?\s?м|м²|м2|га\b)"
_KIND_AND_HOUSE = re.compile(
    rf"\s{STREET_KIND}(?!{_AREA}){HOUSE}(?!\d|[.,]\d){BLOCK}?{FLAT}?"
    rf"(?:,\s?{SETTLEMENT})?(?:,?\s?{POSTCODE})?"
)
_WORDS_BEFORE = re.compile(rf"(?<![\w\-]){NAME}(?:\s{NAME}){{0,2}}$")
_CITY_BEFORE = re.compile(rf"(?:{POSTCODE},?\s?)?(?:{SETTLEMENT},?\s)?$")
_AREA_WORD = re.compile(r"(?i:загальн|житлов|нежитлов|корисн|земельн)")
_LOOK_BACK = 120  # characters before the street type


class AddressRecognizer:
    type = "ADDRESS"

    def find(self, text: str) -> list[Entity]:
        found = []
        for m in _ADDRESS.finditer(text):
            start, end = m.span()
            while end > start and text[end - 1] in " ,":
                end -= 1
            score = 0.9 if m.group("house") else 0.6
            found.append(Entity(start, end, self.type, score, "AddressRecognizer"))
        found.extend(self._name_first(text))
        return found

    def _name_first(self, text: str) -> list[Entity]:
        found = []
        for m in _KIND_AND_HOUSE.finditer(text):
            start = _street_name_start(text, m.start())
            if start is None:
                continue
            city = _CITY_BEFORE.search(text, max(0, start - _LOOK_BACK), start)
            if city:
                start = city.start()
            found.append(Entity(start, m.end(), self.type, 0.9, "AddressRecognizer"))
        return found


def _street_name_start(text: str, end: int) -> int | None:
    """Where the street name that ends at `end` starts; None if it is not a street name."""
    before = _WORDS_BEFORE.search(text, max(0, end - _LOOK_BACK), end)
    if before is None:
        return None
    words = list(re.finditer(r"\S+", before.group(0)))
    nearest = words[-1].group(0)
    if _AREA_WORD.match(nearest):
        return None
    # «Велика Васильківська вул.» or «Лесі Українки бульв.»
    tag = "ADJF" if morph.has_tag(nearest, "ADJF") else "gent"
    start = None
    for word in reversed(words):
        if not morph.has_tag(word.group(0), tag):
            break
        start = before.start() + word.start()
    return start
