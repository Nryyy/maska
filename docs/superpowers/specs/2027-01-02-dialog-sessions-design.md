# Dialog sessions: design

Status: approved (approach B). Date: 2027-01-02.

## Why

`Masker.mask()` numbers labels from 1 on every call. In a dialog, the same label then
means different people in different messages:

```
turn 1  Погоджує Іваненко П.М.                     -> Погоджує <PERSON_1>
turn 2  Передай Ковальчуку Дмитру і Іваненку П.М.   -> Передай <PERSON_1> і <PERSON_2>
```

The model sees one `<PERSON_1>` for two people, and the caller cannot merge the two
mappings. With a session, turn 2 becomes `Передай <PERSON_2> і <PERSON_1>`.

The intended users are developers who build multi-turn LLM chats. The OpenAI-compatible
proxy (issue #2) needs the same thing.

## Goals

- One label means one value for the whole dialog.
- A dialog can continue after a restart or in another process.
- The HTTP service stays stateless and stores nothing.
- `Masker.mask()` and existing HTTP requests behave exactly as before.
- Masking the same message again gives the same text, so a client can resend its history.

## Non-goals

- Storage, encryption at rest, expiry and session IDs. The caller keeps the mapping,
  and it contains personal data.
- The proxy, streaming, and choosing the grammatical case when restoring.
- Changes to what is detected. A session does not search for known values: if
  «паспорт КВ 482913» was masked, a later «КВ 482913» without a keyword is still missed.
- Changes to the rules that decide whether two names are the same person.

**Anti-goal:** labels leaking between dialogs. There is no global or default session.

## Approaches

| | How | Trade-off |
|---|---|---|
| A. `mask(text, mapping=...)` | The caller passes the mapping each time | Smallest API, but forgetting the argument once silently brings the bug back |
| **B. `Session`, resumed from its mapping (recommended)** | An object holds the dialog; its mapping is also its saved state | One small class; one rare case is lost on resume (see Limits) |
| C. `Session` with its own state format | Also saves reserved labels and name lemmas | Exact resume, but a second, versioned format that callers must store and send |

B is recommended because callers already store the mapping, and the HTTP API can use it
without server state. In a throwaway prototype (no spaCy), a session kept in memory and
one rebuilt from its mapping before every turn gave the same labels in all 336 orderings
of inflected full names tried (before the paired-name fix; see Limits). Rebuilding with 1000 names took about 7 ms.

## Library API

```python
masker = Masker()
session = masker.session()  # one per dialog

r = session.mask("Погоджує Іваненко П.М.")
reply = call_your_llm(r.text)
session.unmask(reply).text

save(session.mapping)  # plain dict[str, str], JSON-ready
session = masker.session(load())  # continue later
```

- `Masker.session(mapping: Mapping[str, str] | None = None) -> Session`
- `Session.mask(text) -> MaskResult`
- `Session.unmask(text) -> UnmaskResult`
- `Session.mapping`: a copy, so changing it does not change the session.

`Session` is exported from `maska`. Callers create it through `masker.session()`.

## Behaviour

1. **`MaskResult.mapping` is the whole dialog so far**, as a snapshot. The model may use a
   label from an earlier turn, so a mapping of the last message alone would not restore it.
   `MaskResult.labels` still lists only this text's labels.
2. **The first form is kept.** If turn 1 has «Іваненко П.М.» and turn 2 «Іваненку П.М.»,
   the mapping keeps the first. This is today's rule, applied to the dialog.
3. **Labels typed in the text:**
   - not in the mapping: reserved for the rest of the session and never assigned;
   - already in the mapping: treated as a reference to that value, and `unmask` restores it.
4. **Resuming.** Keys are normalized (`< person_1 >` becomes `<PERSON_1>`). Names are
   loaded in label-number order, because some databases do not keep key order. For each
   type, numbering continues after the highest number in the mapping.
5. **Bad mapping.** A key that is not a label, or two keys that normalize to the same
   label, raises `ValueError`. The message contains neither the key nor the value.
6. **Settings are not saved.** Resume with the same `lang` and `merge_inflections`.
   With `merge_inflections=False`, only identical strings share a label.
7. **Errors.** Detection runs before any state changes, so a failed `mask()` leaves the
   session as it was.
8. **Threads.** A `Masker` can serve many sessions. A single `Session` is not
   thread-safe; messages in one dialog are ordered anyway.

## HTTP API

`POST /mask` gets an optional `mapping`. The response returns the whole updated mapping,
which the client stores and sends with the next message:

```json
{"text": "Передай Ковальчуку Дмитру і Іваненку П.М.",
 "mapping": {"<PERSON_1>": "Іваненко П.М."}}
```

```json
{"text": "Передай <PERSON_2> і <PERSON_1>",
 "mapping": {"<PERSON_1>": "Іваненко П.М.", "<PERSON_2>": "Ковальчуку Дмитру"}}
```

(`entities` and `lang` are omitted here.)

- Without `mapping`, the response is the same as today.
- An invalid mapping, or one with more than 10 000 entries, returns 422 without echoing it.
- `/unmask` does not change.
- Two parallel requests with the same mapping can both assign the same new label.
  The client must send one dialog's messages in order.

## Code changes

| File | Change |
|---|---|
| `src/maska/session.py` (new) | `Session`: allocator, name clusters, exact values, mapping. Takes over `_assign_labels` |
| `src/maska/masker.py` | `session()`; `mask(text)` becomes `self.session().mask(text)`, so there is one code path |
| `src/maska/labels.py` | `LabelAllocator`: reserve the labels of another text; continue after a given label |
| `src/maska/api.py` | Optional `mapping` in `MaskRequest`, the size limit, the 422 |
| `src/maska/__init__.py` | Export `Session` |
| `README.md`, `CHANGELOG.md` | A "Dialogs" section, the HTTP field, the limits below |

`persons.py` (after the paired-name fix), `check.py` and the recognizers stay as they are. `check_labels(reply,
session.mapping, r.text)` already works: labels from earlier turns are not "unknown".

To avoid an import cycle, `session.py` imports `Masker` only for type checking, and
`MaskResult` / `UnmaskResult` move to `session.py`. `maska.masker` keeps exporting them.

## Tests

Written first, without spaCy, with invented data only.

- The two-turn example above; a third turn that reuses both labels.
- Inflected forms across turns share a label; the first form stays in the mapping.
- Two sessions of one `Masker` do not affect each other.
- Resuming through JSON before every turn gives the same result as one live session,
  including when the keys come back in another order.
- Masking the same message twice gives the same text and adds nothing to the mapping.
- A typed label is never assigned in later turns; a typed known label is restored.
- After resuming from a mapping that holds only `<PERSON_2>`, the next name gets `<PERSON_3>`.
- Invalid and duplicate keys raise `ValueError` without the data in the message.
- Changing `session.mapping` or `result.mapping` does not change the session.
- HTTP: two turns, a request without `mapping`, 422 for a bad or oversized mapping, and
  no personal data in errors or logs.
- All existing tests pass unchanged; `eval/evaluate.py` numbers do not move.

## Limits to document

- **Typed labels after a resume.** If a user typed `<PERSON_5>` while the mapping only
  reached `<PERSON_2>`, a resumed session does not know it is taken and may later assign
  it. A live session does not have this problem. Approach C would fix it.
- **Namesakes.** Names that match are treated as one person, now across the whole dialog.
  Paired names («Петренко Валентин» / «Петренко Валентина») were fixed separately and stay
  apart, except for forms that are ambiguous in themselves.
- **Ambiguous first form after a resume.** A live session learns from later turns that
  «Валентину» meant «Валентин». The mapping keeps only the first form, so a resumed
  session forgets this and may give «Валентина» the same label.

## Left to the builder

Private names and helper structure.
