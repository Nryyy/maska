"""Dates of birth: «04.11.1990 р.н.», «дата народження 04.11.1990», «1978 р.н.».

Contract dates and deadlines must stay, so a date counts only when birth words stand
right next to it. A window of characters is not enough: in «свідоцтво про народження
…, видане 12.05.2015» the date is not a birth date.
"""

from __future__ import annotations

import re

from maska.languages.uk.patterns import UP
from maska.recognizers.base import RegexRecognizer

_DAY = r"(?:0?[1-9]|[12]\d|3[01])"
_MONTH = r"(?:0?[1-9]|1[0-2])"
_YEAR = r"(?:19|20)\d{2}"
_MONTH_NAME = (
    r"(?i:січня|лютого|березня|квітня|травня|червня|липня|серпня|вересня|жовтня|"
    r"листопада|грудня)"
)

# «р.н.», «року народження», but not «р. н.е.»
_AFTER = re.compile(r"\s?(?:р\.?\s?н\b(?!\.?\s?е\b)|(?:року|р\.)\s?народження\b)", re.I)

# «в м. Київ», «у Білій Церкві,»
_PLACE = (
    rf"(?:\s(?i:[ув])\s(?i:(?:м|с|смт)\.\s?|місті\s|селі\s)?"
    rf"[{UP}][\w'’ʼ\-]*(?:\s[{UP}][\w'’ʼ\-]*)?,?)?"
)
# «р.н.» needs a colon here and «року народження» is left out: in «1978 р.н., 15.04.2026»
# they belong to the date before them.
_BEFORE = re.compile(
    r"(?:\b(?i:(?:дат[аиоуі]\w?|рік|день|дня)(?:\s(?:і|й|та)\sмісце)?\sнародження"
    r"|нар\.|д\.\s?н\.|р\.\s?н\.(?=\s?:))(?:\s?\([^()\d]*\))?"
    r"|\b(?i:народи(?:вся|лася|лась|лися|лись)|народжен(?:ий|а|ого|ої|ому|ій|им|ою|і|их))"
    rf"{_PLACE})"
    r"[\s:,–—\-]*(?:(?i:[ув])\s)?$"
)
_LOOK_BACK = 80  # characters before the date


class BirthDateRecognizer(RegexRecognizer):
    """The date alone, without «р.н.» or «року», so the masked text still says what it is."""

    type = "BIRTHDATE"
    score = 0.95
    # 04.11.1990, 1990-11-04, 4 листопада 1990, or the year alone
    pattern = re.compile(
        r"(?<![\w./\-])(?<!\d[–—])"
        rf"(?:{_DAY}(?P<sep>[./\-]){_MONTH}(?P=sep)(?:{_YEAR}|\d{{2}})"
        rf"|{_YEAR}-{_MONTH}-{_DAY}"
        rf"|[«\"]?{_DAY}[»\"]?\s{_MONTH_NAME}\s{_YEAR}"
        rf"|{_YEAR})"
        r"(?![/\-]|[.,]\d|(?!(?i:р|року)\b)\w)"  # «1978р.н.» is often typed without a space
    )

    def validate(self, value: str, text: str, start: int) -> float | None:
        if _AFTER.match(text, start + len(value)):
            return self.score
        before = text[max(0, start - _LOOK_BACK) : start]
        return self.score if _BEFORE.search(before) else None
