"""Regex pieces shared by the Ukrainian recognizers."""

from __future__ import annotations

UP = "А-ЯІЇЄҐ"  # uppercase Ukrainian letters, for character classes
LO = "а-яіїєґ'’ʼ"  # lowercase letters and the apostrophes used inside words

# Street type words: «вул.», «проспекту», «площею», «набережної». Abbreviations come
# before the full words they prefix («просп.» before «проспект» before bare «просп»).
STREET_KIND = (
    r"(?i:вул\.|вулиц[яіюе]|просп\.|проспект[уіа]?|пров\.|провулок|провулку|бул\.|бульв\.|"
    r"бульвар[уі]?|пл\.|площ(?:ею|[аіу])|наб\.|набережн[аіуо]ї?|шосе|узвіз|узвозі|майдан[уі]?|"
    r"мкр\.|мікрорайон[уі]?|просп)"
)
