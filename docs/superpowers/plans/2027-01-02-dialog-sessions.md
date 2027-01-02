# Dialog Sessions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One label means one value for a whole multi-turn dialog, in the library and over HTTP.

**Architecture:** A new `Session` owns the per-dialog state that `Masker.mask()` now creates and throws away: label numbers, name clusters, exact values and the mapping. `Masker.mask()` becomes a one-message session, so there is one code path. A session is resumed from its mapping, which also lets the HTTP service stay stateless.

**Tech Stack:** Python 3.12+, pymorphy3, FastAPI/pydantic, pytest, ruff.

**Spec:** `docs/superpowers/specs/2027-01-02-dialog-sessions-design.md` (approach B)

**Prerequisite:** the paired-name fix (`tests/test_persons.py`, `PersonClusters(lemmas, name_lemmas)` and `PersonClusters.parse`) is committed first, as its own change.

## Global Constraints

- The core keeps zero dependencies.
- `Masker.mask()` and HTTP requests without `mapping` return exactly what they return today. Existing tests are not edited.
- No global or default session.
- Errors and logs never contain mapping keys, mapping values or texts.
- HTTP mapping limit: 10 000 entries.
- Invented data only. Tests run without spaCy.
- `uv run ruff check .` and `uv run ruff format --check .` pass before every commit.
- Work on a branch, not on `main`.

## Review Focus

1. The model answers with a label from an earlier turn: it is restored (Task 2, `test_result_has_whole_mapping_but_only_its_own_labels`).
2. A chat client resends its history, masked or restored: labels do not change (Task 2, `test_resent_and_restored_messages_keep_labels`).
3. Detection fails on one message: the dialog continues undamaged (Task 2, `test_failed_mask_leaves_session_unchanged`).
4. A mapping key has thousands of digits, which `int()` refuses: a clean error, not a crash (Task 3, the `huge-number` case).
5. Personal data used as a mapping key: FastAPI puts the key in the error's `loc`, so today's `/unmask` echoes it too. Neither endpoint may (Task 4, the `bad-value-type` case and `test_unmask_validation_error_does_not_echo_mapping_keys`).

---

### Task 1: Label numbering that spans several texts

**Files:**
- Modify: `src/maska/labels.py` (`LabelAllocator`)
- Test: `tests/test_labels.py`

**Interfaces:**
- Produces: `LabelAllocator.reserve(text: str) -> None`, `LabelAllocator.resume_after(label: str) -> None`. `LabelAllocator(text)` and `.new(kind)` keep their behaviour.

- [ ] **Step 1: Add the failing tests**

```python
def test_allocator_reserves_later_texts():
    alloc = LabelAllocator()
    assert alloc.new("PERSON") == "<PERSON_1>"
    alloc.reserve("шаблон <PERSON_2>")
    assert alloc.new("PERSON") == "<PERSON_3>"


def test_allocator_resumes_after_highest_label():
    alloc = LabelAllocator()
    for label in ("<PERSON_4>", "<PERSON_2>"):
        alloc.resume_after(label)
    assert alloc.new("PERSON") == "<PERSON_5>"
    assert alloc.new("EMAIL") == "<EMAIL_1>"
```

- [ ] **Step 2: Run** `uv run pytest tests/test_labels.py -v`. Expected: both new tests FAIL with `AttributeError`.

- [ ] **Step 3: Implement both methods.** `reserve` adds every label in the text to the reserved set; `__init__` calls it. `resume_after` takes a canonical label, raises `ValueError("not a label")` for anything else, and raises that type's counter to the label's number, never lowering it.

- [ ] **Step 4: Run** `uv run pytest tests/test_labels.py -v`. Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/maska/labels.py tests/test_labels.py
git commit -m "feat: number labels across several texts"
```

### Task 2: `Session` in memory

**Files:**
- Create: `src/maska/session.py`
- Modify: `src/maska/masker.py`, `src/maska/__init__.py`
- Test: `tests/test_session.py` (new)

**Interfaces:**
- Consumes: Task 1; `PersonClusters(lemmas, name_lemmas)` with `.find(surface) -> (mention, label | None)` and `.add(mention, label)`.
- Produces: `Masker.session() -> Session`; `Session.mask(text: str) -> MaskResult`; `Session.unmask(text: str) -> UnmaskResult`; `Session.mapping -> dict[str, str]` (property, a copy). `MaskResult` and `UnmaskResult` are defined in `maska.session` and still importable from `maska` and `maska.masker`.

- [ ] **Step 1: Create `tests/test_session.py`**

```python
import pytest

from maska import Masker

TURN_1 = "Погоджує Іваненко П.М."
TURN_2 = "Передай Ковальчуку Дмитру і Іваненку П.М."
TURN_3 = "Ковальчук Дмитро згоден, Іваненко П.М. теж."
MASKED = [
    "Погоджує <PERSON_1>",
    "Передай <PERSON_2> і <PERSON_1>",
    "<PERSON_2> згоден, <PERSON_1> теж.",
]


def test_labels_are_stable_across_turns(masker):
    session = masker.session()
    assert [session.mask(t).text for t in (TURN_1, TURN_2, TURN_3)] == MASKED
    assert session.mapping == {"<PERSON_1>": "Іваненко П.М.", "<PERSON_2>": "Ковальчуку Дмитру"}


def test_result_has_whole_mapping_but_only_its_own_labels(masker):
    session = masker.session()
    session.mask(TURN_1)
    r = session.mask("Пошта a@example.com")
    assert r.labels == ["<EMAIL_1>"]
    assert r.mapping == {"<PERSON_1>": "Іваненко П.М.", "<EMAIL_1>": "a@example.com"}
    assert session.unmask("<PERSON_1>, <EMAIL_1>").text == "Іваненко П.М., a@example.com"


def test_sessions_are_isolated(masker):
    first, second = masker.session(), masker.session()
    first.mask(TURN_1)
    assert second.mask("Погоджує Бондар О.І.").mapping == {"<PERSON_1>": "Бондар О.І."}
    assert first.mapping == {"<PERSON_1>": "Іваненко П.М."}


def test_resent_and_restored_messages_keep_labels(masker):
    session = masker.session()
    masked = session.mask(TURN_2).text
    before = session.mapping
    assert session.mask(TURN_2).text == masked
    assert session.mask(session.unmask(masked).text).text == masked
    assert session.mapping == before


def test_typed_label_is_never_assigned_later(masker):
    session = masker.session()
    assert session.mask("Шаблон <PERSON_1>").text == "Шаблон <PERSON_1>"
    assert session.mask(TURN_1).text == "Погоджує <PERSON_2>"


def test_typed_known_label_is_restored(masker):
    session = masker.session()
    session.mask(TURN_1)
    masked = session.mask("Хто такий <PERSON_1>?").text
    assert session.unmask(masked).text == "Хто такий Іваненко П.М.?"


def test_mappings_are_copies(masker):
    session = masker.session()
    result = session.mask(TURN_1)
    result.mapping.clear()
    session.mapping.clear()
    assert session.mapping == {"<PERSON_1>": "Іваненко П.М."}


def test_failed_mask_leaves_session_unchanged(monkeypatch):
    masker = Masker(ner=False)
    session = masker.session()
    session.mask(TURN_1)
    with monkeypatch.context() as mp:
        mp.setattr(masker, "find", lambda text: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            session.mask("Шаблон <PERSON_2>")
    assert session.mask("Погоджує Бондар О.І.").text == "Погоджує <PERSON_2>"


def test_without_merging_only_identical_strings_share_a_label():
    session = Masker(ner=False, merge_inflections=False).session()
    session.mask(TURN_1)
    assert session.mask("Передай Іваненку П.М.").text == "Передай <PERSON_2>"
    assert session.mask(TURN_1).text == "Погоджує <PERSON_1>"
```

- [ ] **Step 2: Run** `uv run pytest tests/test_session.py -v`. Expected: FAIL with `'Masker' object has no attribute 'session'`.

- [ ] **Step 3: Implement.**
  - Move `MaskResult`, `UnmaskResult`, `_substitute` and the logic of `Masker._assign_labels` to `session.py`. Delete `_assign_labels`. Import `Masker` there only under `TYPE_CHECKING`.
  - `Session.mask` order matters: `masker.find(text)` first, then reserve the text's labels, then assign. This is what keeps a failed call harmless.
  - The mapping keeps the first surface per label. `MaskResult.mapping` is a copy of the whole dialog's mapping.
  - `Masker.mask(text)` returns `self.session().mask(text)`. `Session.unmask` calls `masker.unmask(text, <mapping>)`.
  - Export `Session` from `maska`, including `__all__`.

- [ ] **Step 4: Run** `uv run pytest`. Expected: all PASS, with no edits to existing tests.

- [ ] **Step 5: Commit**

```bash
git add src/maska tests/test_session.py
git commit -m "feat: keep labels stable across a dialog with Masker.session()"
```

### Task 3: Resume a session from its mapping

**Files:**
- Modify: `src/maska/session.py`, `src/maska/masker.py`
- Test: `tests/test_session.py`

**Interfaces:**
- Consumes: `LabelAllocator.resume_after` (Task 1), `PersonClusters.parse(surface)`.
- Produces: `Masker.session(mapping: Mapping[str, str] | None = None) -> Session`; raises `ValueError` on a bad mapping.

- [ ] **Step 1: Add `import json` at the top of `tests/test_session.py` and append**

```python
@pytest.mark.parametrize("reverse", [False, True])
def test_resume_before_every_turn(masker, reverse):
    mapping, out = {}, []
    for turn in (TURN_1, TURN_2, TURN_3):
        r = masker.session(mapping).mask(turn)
        out.append(r.text)
        mapping = json.loads(json.dumps(r.mapping))
        if reverse:
            mapping = dict(reversed(mapping.items()))
    assert out == MASKED


def test_resume_continues_after_highest_number(masker):
    session = masker.session({"<PERSON_2>": "Іваненко П.М."})
    assert session.mask("Погоджує Бондар О.І.").text == "Погоджує <PERSON_3>"


def test_resume_normalizes_and_keeps_other_types(masker):
    session = masker.session({"< person_1 >": "Іваненко П.М.", "<ORG_1>": "Ромашка"})
    assert session.mapping == {"<PERSON_1>": "Іваненко П.М.", "<ORG_1>": "Ромашка"}
    assert session.unmask("<ORG_1>").text == "Ромашка"


def test_resume_copies_the_callers_mapping(masker):
    mapping = {"<PERSON_1>": "Іваненко П.М."}
    masker.session(mapping).mask("Погоджує Бондар О.І.")
    assert mapping == {"<PERSON_1>": "Іваненко П.М."}


@pytest.mark.parametrize(
    "mapping",
    [
        {"Таємний": "Іваненко П.М."},
        {"<PERSON_1>": "Іваненко П.М.", "<person_01>": "Таємний"},
        {"<PERSON_" + "9" * 5000 + ">": "Таємний"},
    ],
    ids=["not-a-label", "duplicate", "huge-number"],
)
def test_bad_mapping_is_rejected_without_echo(masker, mapping):
    with pytest.raises(ValueError) as e:
        masker.session(mapping)
    assert "Таємний" not in str(e.value) and "Іваненко" not in str(e.value)
```

- [ ] **Step 2: Run** `uv run pytest tests/test_session.py -v`. Expected: the new tests FAIL because `session()` takes no mapping.

- [ ] **Step 3: Implement loading.**
  - Normalize each key with `LABEL_RE.fullmatch` and `canonical_label`. `canonical_label` itself raises `ValueError` for a huge number; replace that error too.
  - Messages, exactly: `mapping has a key that is not a label like <PERSON_1>` and `mapping has two keys for the same label`.
  - Load entries sorted by type and then by **number**, not by label text (`<PERSON_10>` comes after `<PERSON_2>`). For each: `resume_after`, register the exact value unless a lower label already has it, and for `PERSON` add `parse(value)` to the clusters. Do not use `find()` here: it can change other clusters.

- [ ] **Step 4: Run** `uv run pytest`. Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/maska tests/test_session.py
git commit -m "feat: resume a dialog session from its mapping"
```

### Task 4: `mapping` in `POST /mask`

**Files:**
- Modify: `src/maska/api.py`
- Test: `tests/test_api.py`

**Interfaces:**
- Consumes: `Masker.session(mapping)` (Task 3).
- Produces: optional `mapping` in the `/mask` request; the response's `mapping` covers the whole dialog.

- [ ] **Step 1: Add the failing tests**

```python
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
```

- [ ] **Step 2: Run** `uv run pytest tests/test_api.py -v`. Expected: the new tests FAIL.

- [ ] **Step 3: Implement.**
  - `MAX_MAPPING = 10_000`; `MaskRequest.mapping: dict[str, str] | None = Field(None, max_length=MAX_MAPPING)`.
  - In `mask()`, only the `masker.session(req.mapping)` call goes inside `try`; `ValueError` becomes `HTTPException(422, str(e)) from None`. Errors from masking itself must not turn into 422.
  - In the validation error handler, return only the first two parts of `loc` (`body`, field name).

- [ ] **Step 4: Run** `uv run pytest`. Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/maska/api.py tests/test_api.py
git commit -m "feat(api): continue a dialog by sending its mapping to /mask"
```

### Task 5: Documentation and final check

**Files:**
- Modify: `README.md`, `CHANGELOG.md`

- [ ] **Step 1: README.**
  - After "Mask, call the LLM, unmask", add "Dialogs" with the library example from the spec, one sentence that `mapping` contains personal data and must be stored accordingly, and one that a session is not thread-safe.
  - In "HTTP API", add the two-turn request and response from the spec, the 10 000 limit, and that one dialog's messages are sent in order.
  - In "How it works", add `session.py` to the file tree.
  - In "Limitations", add all three items from the spec's "Limits to document".

- [ ] **Step 2: CHANGELOG, under Unreleased.** Added: `Masker.session()` and `mapping` in `POST /mask`. Fixed: validation errors no longer echo mapping keys.

- [ ] **Step 3: Run the full check**

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run python eval/evaluate.py --lang uk --no-ner
```

Expected: all pass; the `ALL` row is still `99.5% 96.3% 97.9%`.

- [ ] **Step 4: Commit**

```bash
git add README.md CHANGELOG.md
git commit -m "docs: dialog sessions"
```
