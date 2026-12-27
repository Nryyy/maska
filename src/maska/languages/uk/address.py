"""Street addresses: «вул. Хрещатик, буд. 22, кв. 5», with optional postcode and city."""

from __future__ import annotations

import re

from maska.entity import Entity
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
        return found
