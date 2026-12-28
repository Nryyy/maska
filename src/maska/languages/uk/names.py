"""Person names without ML: initials patterns plus pymorphy3 name tags."""

from __future__ import annotations

import re

from maska.entity import Entity
from maska.languages.uk import morph
from maska.languages.uk.patterns import LO, STREET_KIND, UP

WORD = rf"[{UP}][{LO}]+(?:-[{UP}][{LO}]+)?"
INITIALS = rf"[{UP}]\.\s?[{UP}]\."
ONE_INITIAL = rf"[{UP}]\."

_TOKEN = re.compile(rf"{WORD}|[{UP}]\.")

# Words before a capitalized word that make it a street, an organization, etc., not a person.
# Whole words only («час.» is not «с.»), except for compounds such as «Ощадбанк».
_NOT_PERSON_BEFORE = re.compile(
    rf"(?:(?<!\w)(?:{STREET_KIND}|(?i:м\.|с\.|смт|місто|міста|селище|область|обл\.|район|р-н|"
    r"ТОВ|ПрАТ|АТ|КП|ДП|компані[яї]|імені|ім\.))|(?i:банк[уі]?))\s*[«\"]?\s*$"
)
_PERSON_CONTEXT = re.compile(
    r"(?i:гр\.|громадян(?:ин|ка|ина|ки|ці|инові|ину|кою)?|пан|пані|пана|паном|панові|"
    r"директор\w*|керівник\w*|менеджер\w*|бухгалтер\w*|юрист\w*|адвокат\w*|нотаріус\w*|"
    r"працівни\w*|співробітни\w*|начальни\w*|заступни\w*|інженер\w*|лікар\w*|"
    r"фоп|позивач\w*|відповідач\w*|орендар\w*|орендодав\w*|підписав\w*|погоджу\w*|"
    r"виконавець|виконавця|виконавцем|відповідальн\w*)\s*$"
)
# Punctuation that sets off a form of address: «Привіт, Богдане», «Богдане, …», «Ромо!»
_ADDRESS_START = re.compile(r",\s*$")
_ADDRESS_END = re.compile(r"\s*[,!]")


class InitialsNameRecognizer:
    """«Іваненко П.М.», «П.М. Іваненко», «Іваненко П. М.», «Іваненко-Петренко О.»."""

    type = "PERSON"
    _patterns = (
        (re.compile(rf"(?<![\w.])({WORD})\s+{INITIALS}"), 0.9, True),
        (re.compile(rf"(?<![\w.]){INITIALS}\s?({WORD})"), 0.9, False),
        (re.compile(rf"(?<![\w.])({WORD})\s+{ONE_INITIAL}(?!\s?[{UP}]\.)"), 0.6, True),
        (re.compile(rf"(?<![\w.]){ONE_INITIAL}\s?({WORD})"), 0.6, False),
    )

    def find(self, text: str) -> list[Entity]:
        found = []
        for pattern, score, surname_first in self._patterns:
            for m in pattern.finditer(text):
                surname = m.group(1)
                if _NOT_PERSON_BEFORE.search(text[max(0, m.start() - 25) : m.start()]):
                    continue
                s = score
                if score < 0.9:
                    # One initial: only if the word really looks like a surname.
                    if "Surn" not in morph.name_tags(surname):
                        continue
                    s = 0.75
                elif not surname_first and not _looks_like_surname(surname):
                    s = 0.7
                found.append(Entity(m.start(), m.end(), self.type, s, "InitialsNameRecognizer"))
        return found


def _looks_like_surname(word: str) -> bool:
    return "Surn" in morph.name_tags(word) or not morph.is_known(word)


class MorphNameRecognizer:
    """Runs of capitalized words that pymorphy3 tags as Name, Surn or Patr."""

    type = "PERSON"

    def find(self, text: str) -> list[Entity]:
        tokens = [m for m in _TOKEN.finditer(text) if not m.group(0).endswith(".")]
        found: list[Entity] = []
        run: list[re.Match[str]] = []

        def flush() -> None:
            if run:
                ent = self._score_run(text, run)
                if ent:
                    found.append(ent)
            run.clear()

        for tok in tokens:
            tags = morph.name_tags(tok.group(0))
            if not tags:
                flush()
                continue
            if run and not re.fullmatch(r"\s+", text[run[-1].end() : tok.start()]):
                flush()
            run.append(tok)
        flush()
        return found

    def _score_run(self, text: str, run: list[re.Match[str]]) -> Entity | None:
        start, end = run[0].start(), run[-1].end()
        before = text[max(0, start - 30) : start]
        if _NOT_PERSON_BEFORE.search(before):
            return None
        words = [t.group(0) for t in run]
        tags = [morph.name_tags(w) for w in words]
        at_sentence_start = re.search(r"(^|[.!?…:\n]\s*|^\s*[-–—•]\s*)$", before) is not None
        context = _PERSON_CONTEXT.search(before) is not None
        if len(run) >= 2:
            # Two name-like words in a row: «Петро Іваненко», «Олені Петрівні».
            strong = sum(
                1
                for w, t in zip(words, tags, strict=True)
                if ("Patr" in t or "Surn" in t) or not morph.has_common_reading(w)
            )
            score = 0.85 if strong >= 1 else 0.55
        else:
            word, t = words[0], tags[0]
            if "Patr" in t:
                score = 0.6
            elif "Surn" in t and not morph.has_common_reading(word):
                score = 0.55
            elif not morph.has_common_reading(word):
                score = 0.5  # a first name with no other meaning: «Тарас», «Марині»
            else:
                score = 0.3  # «Віра», «Надія», «Олена» (also common nouns)
            if at_sentence_start and morph.has_common_reading(word):
                score -= 0.1
            set_off = _ADDRESS_START.search(before) or _ADDRESS_END.match(text, end)
            if set_off and morph.is_vocative_name(word):
                score = max(score, 0.5)
        if context:
            score = min(0.95, score + 0.3)
        return Entity(start, end, self.type, round(score, 2), "MorphNameRecognizer")
