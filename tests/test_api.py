import logging

import pytest
from fastapi.testclient import TestClient

from maska import Masker
from maska.api import create_app

SECRET = "Погоджує Іваненко П.М., ivanenko@example.com, тел. +380 67 123 45 67"


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app(lambda lang: Masker(lang=lang, ner=False))) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "uk" in body["languages"]
    assert "uk" in body["loaded"]


def test_mask_unmask_roundtrip(client):
    m = client.post("/mask", json={"text": SECRET}).json()
    assert m["text"] == "Погоджує <PERSON_1>, <EMAIL_1>, тел. <PHONE_1>"
    assert {e["label"] for e in m["entities"]} == set(m["mapping"])
    u = client.post("/unmask", json={"text": m["text"] + " <PERSON_9>", "mapping": m["mapping"]})
    assert u.json() == {"text": SECRET + " <PERSON_9>", "unknown_labels": ["<PERSON_9>"]}


def test_stateless(client):
    """The server does not remember mappings: unmask without one changes nothing."""
    m = client.post("/mask", json={"text": SECRET}).json()
    u = client.post("/unmask", json={"text": m["text"], "mapping": {}}).json()
    assert u["text"] == m["text"]


def test_validation_error_does_not_echo_input(client):
    r = client.post("/unmask", json={"text": SECRET, "mapping": "not a dict"})
    assert r.status_code == 422
    assert "Іваненко" not in r.text and "not a dict" not in r.text


def test_no_text_in_logs(client, caplog):
    with caplog.at_level(logging.DEBUG):
        m = client.post("/mask", json={"text": SECRET}).json()
        client.post("/unmask", json={"text": m["text"], "mapping": m["mapping"]})
    logged = "\n".join(r.getMessage() for r in caplog.records)
    for secret in ("Іваненко", "ivanenko@example.com", "123 45 67"):
        assert secret not in logged


def test_lang_field(client):
    r = client.post("/mask", json={"text": SECRET, "lang": "uk-UA"}).json()
    assert r["lang"] == "uk"
    assert "<PERSON_1>" in r["text"]


def test_unknown_language_is_rejected(client):
    r = client.post("/mask", json={"text": SECRET, "lang": "xx"})
    assert r.status_code == 422
    assert "Іваненко" not in r.text


def test_dialog_over_http(client):
    first = client.post("/mask", json={"text": "Погоджує Іваненко П.М."}).json()
    second = client.post(
        "/mask",
        json={"text": "Передай Ковальчуку Дмитру і Іваненку П.М.", "mapping": first["mapping"]},
    ).json()
    assert second["text"] == "Передай <PERSON_2> і <PERSON_1>"
    assert second["mapping"] == {
        "<PERSON_1>": "Іваненко П.М.",
        "<PERSON_2>": "Ковальчуку Дмитру",
    }


@pytest.mark.parametrize(
    "mapping",
    [
        {"Таємний": "Іваненко П.М."},
        {"Таємний": 5},
        {f"<PERSON_{i}>": "Таємний" for i in range(1, 10_002)},
    ],
    ids=["not-a-label", "bad-value-type", "too-many"],
)
def test_bad_mapping_is_422_without_echo(client, caplog, mapping):
    with caplog.at_level(logging.DEBUG):
        r = client.post("/mask", json={"text": "Привіт", "mapping": mapping})
    assert r.status_code == 422
    assert "Таємний" not in r.text and "Іваненко" not in r.text
    assert "Таємний" not in caplog.text


def test_unmask_validation_error_does_not_echo_mapping_keys(client):
    r = client.post("/unmask", json={"text": "Привіт", "mapping": {"Таємний": 5}})
    assert r.status_code == 422
    assert "Таємний" not in r.text
