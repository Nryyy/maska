"""Check digits for identifiers that have them."""

from __future__ import annotations

# Lengths of IBANs for countries likely to show up in Ukrainian documents.
IBAN_LENGTHS = {
    "UA": 29,
    "PL": 28,
    "DE": 22,
    "GB": 22,
    "FR": 27,
    "IT": 27,
    "ES": 24,
    "NL": 18,
    "CZ": 24,
    "SK": 24,
    "LT": 20,
    "LV": 21,
    "EE": 20,
    "AT": 20,
    "CH": 21,
    "BE": 16,
    "MD": 24,
    "RO": 24,
    "HU": 28,
    "BG": 22,
    "PT": 25,
    "IE": 22,
    "SE": 24,
    "FI": 18,
    "DK": 18,
    "NO": 15,
    "CY": 28,
    "GE": 22,
    "TR": 26,
    "LU": 20,
}


def luhn_ok(digits: str) -> bool:
    if not digits.isdigit():
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def iban_ok(iban: str) -> bool:
    iban = iban.replace(" ", "").upper()
    if len(iban) < 15 or not iban[:2].isalpha() or not iban[2:4].isdigit():
        return False
    expected = IBAN_LENGTHS.get(iban[:2])
    if expected is not None and len(iban) != expected:
        return False
    rearranged = iban[4:] + iban[:4]
    try:
        number = "".join(str(int(ch, 36)) for ch in rearranged)
    except ValueError:
        return False
    return int(number) % 97 == 1
