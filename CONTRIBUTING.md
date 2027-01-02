# Contributing

Thanks for helping. Bug reports, missed entities, new recognizers and new languages are all welcome.

## Ground rule: no real personal data

Issues, pull requests, tests and the evaluation set must contain **invented data only**.
Use:

- e-mail addresses on `example.com`, `example.org`, `example.net`;
- well-known test card numbers (`4111 1111 1111 1111`, `5555 5555 5555 4444`, ...);
- generated RNOKPP and IBAN values (see `maska.recognizers.checksums`);
- names that are common but not tied to a specific real person in context.

## Setup

```bash
uv sync --all-extras --group dev --group model-uk   # spaCy model is ~230 MB
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run python eval/evaluate.py --lang uk             # metrics table
```

Without the model: `uv sync --extra api --extra uk --group dev`. NER tests are then skipped.

## Adding or changing a recognizer

1. A recognizer is any class with `find(text) -> list[Entity]`
   (`src/maska/recognizers/base.py`). Put it where it belongs: `recognizers/common.py`
   if it is the same in every language, `recognizers/countries/<cc>.py` if it depends on
   the country, `languages/<code>/` if it depends on the language. Give each match a `score` in 0..1; the
   resolver drops everything under the threshold (0.4) and keeps the longer of two
   overlapping spans.
2. Register it: in `common_recognizers()`, in the country module's `recognizers()`, or
   in the language's `recognizers` function.
3. Add unit tests in `tests/test_recognizers.py`.
4. Add annotated fragments to `eval/<lang>/dataset.jsonl` (see `eval/README.md`), including
   negative examples that look similar but are not personal data.
5. Run `eval/evaluate.py --lang <code>` before and after, and put both tables in the PR.

A change that improves one type and makes another worse needs a reason in the PR.

## Adding a language

Open an "Add a language" issue first, so the work is not done twice. Then:

1. **Package.** Create `src/maska/languages/<code>/` (ISO 639-1 code) with an
   `__init__.py` that defines `LANGUAGE = Language(...)`
   (`src/maska/languages/base.py`). Use `languages/uk/` as the template. Import
   heavy dependencies inside functions, not at module level: `import maska` must not
   load any language's libraries.
2. **Recognizers.** Person names and addresses at least. Patterns are a fine start;
   NER can come later.
3. **Lemmas.** If the language inflects names, give `lemmas=` a function that returns
   the possible base forms of a word, so that inflected forms of a name get one label.
   Without it, words are compared case-folded, as they are. If the words of a name help
   to read each other (gender, case), also give `name_lemmas=`, which gets them together.
4. **NER (optional).** Set `spacy_model` and `ner_labels` and add a `model-<code>`
   dependency group in `pyproject.toml` with the model's wheel URL.
5. **Dependencies.** Add an extra named after the code in `pyproject.toml`, and list
   the modules it provides in `requires=`, so a missing install gives a clear message.
6. **Countries.** If the language's main country has phone or ID formats that are not
   covered yet, add `src/maska/recognizers/countries/<cc>.py` with `CODE` and
   `recognizers()`, register it in `_COUNTRIES`, and list it in `countries=`.
7. **Register** the language in `_LANGUAGES` (`src/maska/languages/__init__.py`).
8. **Evaluation set.** Add `eval/<code>/dataset.jsonl` with at least 50 invented,
   annotated fragments of several genres, including fragments with no personal data.
   Add the metrics table to the README.
9. **Tests.** `tests/test_languages.py` checks every registered language against the
   common contract automatically. Add unit tests for the new recognizers, and add the
   language to the README's language table and to CHANGELOG.md.

Adding a language must not change results for the existing ones: the CI metrics for
`uk` should stay the same.

## Pull requests

- One topic per PR.
- AI tools are allowed; follow the [AI policy](AI_POLICY.md).
- CI must pass: ruff, tests, eval and the Docker smoke test.
- Update `CHANGELOG.md` under "Unreleased".
- Docs, comments and commit messages are in English. Sample texts are in Ukrainian.

## Reporting a missed entity or false positive

Use the issue templates. Paste a short invented fragment that reproduces the problem
and the output of `Masker().find(text)`.
