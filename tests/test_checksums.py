import pytest

from maska.recognizers.checksums import iban_ok, luhn_ok
from maska.recognizers.countries.ua import rnokpp_check_digit, rnokpp_ok


@pytest.mark.parametrize("code", ["3030526017", "3845581591", "2595083017"])
def test_valid_rnokpp(code):
    assert rnokpp_ok(code)


@pytest.mark.parametrize("code", ["3030526018", "0000000000", "303052601", "30305260a7"])
def test_invalid_rnokpp(code):
    assert not rnokpp_ok(code)


def test_rnokpp_check_digit_roundtrip():
    assert rnokpp_check_digit("303052601") == "7"


def test_luhn():
    assert luhn_ok("4111111111111111")
    assert luhn_ok("5555555555554444")
    assert not luhn_ok("4149499300000003")


def test_iban():
    assert iban_ok("UA873005282616751361341252427")
    assert iban_ok("UA28 3510 0531 4170 5864 9208 3124 0")
    assert iban_ok("DE89370400440532013000")
    assert not iban_ok("UA873005282616751361341252428")
    assert not iban_ok("UA87300528261675136134125242")  # one char short for UA
