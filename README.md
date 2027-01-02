# maska

[![CI](https://github.com/Nryyy/maska/actions/workflows/ci.yml/badge.svg)](https://github.com/Nryyy/maska/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](pyproject.toml)

Pseudonymization of personal data before a text is sent to an LLM. maska replaces
personal data with labels and puts it back into the model's reply.

**Languages:** Ukrainian. The design is multilingual, and more languages are planned
(see [Languages](#languages)).

```python
from maska import Masker

masker = Masker(lang="uk")
result = masker.mask("Погоджує Іваненко П.М., ivanenko@example.com")
result.text  # "Погоджує <PERSON_1>, <EMAIL_1>"
result.mapping  # {"<PERSON_1>": "Іваненко П.М.", "<EMAIL_1>": "ivanenko@example.com"}

restored = masker.unmask(llm_response, result.mapping)
restored.text  # the reply with the original data restored
restored.unknown_labels  # labels missing from the mapping (invented by the model)
```

> **This is pseudonymization, not anonymization.** A job title, a city, dates and
> context can identify a person even without a name. The module reduces how much
> personal data leaves your perimeter; it does not guarantee that nobody can be
> re-identified.

## What is detected

Ukrainian texts, with Ukrainian country identifiers (UA) on by default:

| Type | Examples | How |
|---|---|---|
| `PERSON` | Іваненко П.М., П.М. Іваненко, Ковальчука Дмитра Сергійовича, Тарас | initials patterns, pymorphy3 Name/Surn/Patr tags, spaCy NER |
| `EMAIL` | ivanenko@example.com | regex |
| `PHONE` | +380 67 123 45 67, (044) 235-17-60, 0671234567 | regex, Ukrainian formats (country `UA`) |
| `IBAN` | UA21 3223 1300 … | regex + per-country length + mod 97 |
| `RNOKPP` | 3030526017 (Ukrainian taxpayer number, ІПН) | regex + check digit (country `UA`); lower score without a keyword (РНОКПП/ІПН/код) nearby |
| `PASSPORT` | КВ 482913, серія КВ № 482913, ID-картка 004817263 | regex + a keyword before the number (паспорт, ID-картка; for booklets also серія) (country `UA`) |
| `CARD` | 5555 5555 5555 4444 | regex + Luhn |
| `ADDRESS` | 01001, м. Київ, вул. Лесі Українки, буд. 12, кв. 34 | patterns like «вул./просп./пров. …, буд. …, кв. …»; also «Оболонський просп., 21», if there is a house number |
| `BIRTHDATE` | 04.11.1990 р.н., дата народження 04.11.1990, народився 4 листопада 1990 року, 1978 р.н. | regex + birth words right next to the date; other dates stay |

Not detected: organization names, vehicle plates, addresses without a street type word
(e.g. «Хрещатик, 22»).

## Installation

The core has no dependencies. Each language is an extra, so you install only what
your texts need.

```bash
pip install "maska[uk]"            # Ukrainian
pip install "maska[uk,ner]"        # + spaCy; then install the model:
pip install https://github.com/explosion/spacy-models/releases/download/uk_core_news_lg-3.8.0/uk_core_news_lg-3.8.0-py3-none-any.whl
pip install "maska[uk,api]"        # + HTTP API
```

From a clone, with uv (if `uv` is not on your PATH, run it as `python -m uv`):

```bash
uv sync --extra uk --extra api                        # no spaCy
uv sync --all-extras --group model-uk                 # + spaCy and uk_core_news_lg (~230 MB)
```

Without spaCy, Ukrainian names are found by patterns and pymorphy3, with about 95%
recall. When the language's model is installed, `Masker()` turns NER on automatically.
`Masker(ner=False)` turns it off.

## Usage

### Mask, call the LLM, unmask

```python
from maska import Masker
from maska.check import check_labels

masker = Masker()
result = masker.mask(document)

# Send only result.text to the LLM. Keep result.mapping on your side.
reply = call_your_llm(result.text)

# Optional: check what the model did with the labels
report = check_labels(reply, result.mapping, result.text)
if not report.ok:
    print("invented:", report.unknown, "mangled:", report.mangled)

restored = masker.unmask(reply, result.mapping)
```

Tell the model to keep the labels as they are, for example in the system prompt:
"Use labels such as <PERSON_1> exactly as written; do not change them or invent new ones."

### Dialogs

`mask()` numbers labels from 1 on every call. In a multi-turn chat, use one session per
dialog, so that a label means the same value in every message:

```python
session = masker.session()

session.mask("Погоджує Іваненко П.М.").text  # "Погоджує <PERSON_1>"
r = session.mask("Передай Ковальчуку Дмитру і Іваненку П.М.")
r.text  # "Передай <PERSON_2> і <PERSON_1>"
session.unmask(call_your_llm(r.text)).text

saved = session.mapping  # a plain dict; can be stored as JSON
session = masker.session(saved)  # continue the dialog later
```

`session.mapping` and `r.mapping` cover the whole dialog. They contain personal data, so
store them accordingly. Continue a dialog with the same `Masker` settings. A session is not
thread-safe: mask the messages of one dialog one after another.

### Options

```python
Masker(lang="uk")  # language of the texts (ISO 639-1); "uk" is the default
Masker(countries=["UA"])  # country identifiers (phones, national IDs); default: the language's own
Masker(countries=[])  # only common types (e-mail, IBAN, card) plus names and addresses
Masker(ner=False)  # no spaCy: faster, less memory
Masker(merge_inflections=False)  # don't merge case forms; exact round-trip
Masker(threshold=0.6)  # stricter: fewer false positives, more misses
Masker(thresholds={"RNOKPP": 0.9})  # RNOKPP only with a keyword nearby
masker.find(text)  # detect only, no replacement
```

Each entry in `result.entities` has `start`, `end`, `type` and `score`. The label of
each entity is in `result.labels`, in the same order. `result.lang` is the language used.

An unknown language raises `UnsupportedLanguageError`; a language whose extra is not
installed raises `MissingLanguageDependencies` with the `pip install` command to run.

## Languages

| Code | Language | Extra | NER model | Default countries |
|---|---|---|---|---|
| `uk` | Ukrainian | `maska[uk]` | `uk_core_news_lg` | `UA` |

`maska.available_languages()` and `maska.available_countries()` list what is installed
in the current version.

Recognizers come in three groups, so a new language reuses most of the work:

* **Common:** e-mail, IBAN, payment card. The same in every language.
* **Country:** phone formats and national ID numbers, such as `UA` for the Ukrainian
  phone and РНОКПП. They depend on the country, not the language: a Polish letter can
  contain a Ukrainian phone number, so `Masker(lang="pl", countries=["PL", "UA"])` will
  work once Polish exists.
* **Language:** person names, addresses, birth dates, the spaCy model, and the lemmatizer that
  merges inflected forms of a name.

Labels such as `<PERSON_1>` and the `unmask()` step are the same for every language.
Adding a language is described in [CONTRIBUTING.md](CONTRIBUTING.md#adding-a-language).

## How it works

```
src/maska/
  masker.py      # Masker: mask / unmask
  pipeline.py    # which recognizers run: common + country + language + spaCy NER
  recognizers/   # each has find(text) -> list[Entity(start, end, type, score)]
    common.py    #   e-mail, IBAN, card
    countries/   #   ua.py: phone, RNOKPP, passport
  languages/     # one package per language: uk/ (names, addresses, birth dates, pymorphy3 lemmas)
  resolver.py    # score threshold (0.4, can be set per type); of overlapping spans the longer wins
  labels.py      # label format <TYPE_N>, numbering that skips labels already in the text
  session.py     # Session: labels that stay the same across a dialog
  persons.py     # merging inflected mentions of one name
  check.py       # what the LLM did with the labels
  api.py         # FastAPI
eval/<lang>/     # annotated set per language; eval/evaluate.py computes the metrics
```

* **Same value, same label.** For names, different grammatical cases count as the same
  value: «Іваненку П.М.» and «Іваненка П.М.» both get `<PERSON_1>`. Mentions are
  compared by the language's lemmas (pymorphy3 for Ukrainian; a language without a
  lemmatizer compares words as they are), and word order does not matter
  («Олена Коваленко» = «Коваленко Олени»).
* **Paired names stay apart.** «Петренко Валентин» and «Петренко Валентина» are two
  people; gender and case agreement tells «Валентина Петренка» (him) from «Валентина
  Петренко» (her). Some forms stay ambiguous, such as a bare «Валентину»: it joins the
  only matching person in the text, or gets its own label if there are several.
* **Different forms of a name are not merged.** «Іваненко П.М.», «Іваненко Петро» and a
  bare «Іваненко» get different labels: they may be different people.
* **Labels already in the input are not reused.** If the text already contains
  `<PERSON_1>`, the first detected person gets `<PERSON_2>`. On `unmask`, the user's own
  `<PERSON_1>` stays as it is and is listed in `unknown_labels`.
* **`unmask` tolerates formatting changes:** `< person_1 >` is restored too.
  `[PERSON_1]` or a bare `PERSON_1` is not; `check_labels` reports those.
* `unmask(mask(x)) == x` holds for the whole test set with
  `Masker(merge_inflections=False)`. With merging on (the default), every mention of a
  person is restored in the first form seen in the text.

## Metrics

Ukrainian: 109 fictional fragments (contracts, orders, letters, chats) with 190
annotated entities in `eval/uk/dataset.jsonl`. All names, numbers and addresses in it are invented; see
[eval/README.md](eval/README.md) for how the data was made and the annotation rules.
One command:

```bash
uv run python eval/evaluate.py --lang uk  # also: --no-ner, --presidio, --errors, --model uk_core_news_trf
```

P/R/F1 require an exact match of span and type; the `~` columns count any overlap with
the same type.

**maska, Ukrainian (regex + pymorphy3 + spaCy uk_core_news_lg)**

```
type        gold       P       R      F1        P~      R~     F1~
ADDRESS       18  100.0%  100.0%  100.0%    100.0%  100.0%  100.0%
BIRTHDATE      8  100.0%   87.5%   93.3%    100.0%   87.5%   93.3%
CARD           5  100.0%  100.0%  100.0%    100.0%  100.0%  100.0%
EMAIL         13  100.0%  100.0%  100.0%    100.0%  100.0%  100.0%
IBAN           5  100.0%  100.0%  100.0%    100.0%  100.0%  100.0%
PASSPORT       6  100.0%   83.3%   90.9%    100.0%   83.3%   90.9%
PERSON       109   97.3%  100.0%   98.6%     97.3%  100.0%   98.6%
PHONE         15  100.0%  100.0%  100.0%    100.0%  100.0%  100.0%
RNOKPP        11  100.0%  100.0%  100.0%    100.0%  100.0%  100.0%
ALL          190   98.4%   98.9%   98.7%     98.4%   98.9%   98.7%
```

Without spaCy: PERSON P 99.0% / R 95.4%, overall F1 97.9%.

**Presidio on the same set.** The setup uses the same spaCy model and Presidio's
built-in recognizers for email, UA phone, IBAN and card; its LOCATION is counted as
ADDRESS. See `eval/presidio_baseline.py`.

```
type        gold       P       R      F1        P~      R~     F1~
ADDRESS       18   13.5%   27.8%   18.2%     48.6%  100.0%   65.5%
BIRTHDATE      8  100.0%    0.0%    0.0%    100.0%    0.0%    0.0%
CARD           5  100.0%  100.0%  100.0%    100.0%  100.0%  100.0%
EMAIL         13  100.0%  100.0%  100.0%    100.0%  100.0%  100.0%
IBAN           5  100.0%  100.0%  100.0%    100.0%  100.0%  100.0%
PASSPORT       6  100.0%    0.0%    0.0%    100.0%    0.0%    0.0%
PERSON       109   74.4%   79.8%   77.0%     87.2%   93.6%   90.3%
PHONE         15   93.8%  100.0%   96.8%     93.8%  100.0%   96.8%
RNOKPP        11  100.0%    0.0%    0.0%    100.0%    0.0%    0.0%
ALL          190   67.4%   68.4%   67.9%     81.9%   83.2%   82.5%
```

**How to read these numbers.** The set is small, and the same author wrote both the set
and the detection rules, so the metrics are optimistic. Expect lower numbers on other
texts. A fair estimate needs a separate held-out set that nobody looked at while tuning.
Known errors: spaCy tags the word «Виконавець» ("Contractor") and the title
«Віра, Надія, Любов» as names; and without spaCy, some names that are also common words
are missed («Марина», «Вірі»).

## HTTP API

The service is stateless: the client receives and keeps the `mapping`. Texts and
mappings are not logged: the access log has only method, path and status. Validation
errors do not echo the input back.

```bash
docker build -t maska .
docker run --rm -p 8000:8000 maska

curl -s localhost:8000/health
# {"status":"ok","version":"0.1.0","languages":["uk"],"loaded":{"uk":{"ner":true}}}

curl -s localhost:8000/mask -H 'Content-Type: application/json' \
  -d '{"text":"Погоджує Іваненко П.М., ivanenko@example.com","lang":"uk"}'
# {"text":"Погоджує <PERSON_1>, <EMAIL_1>","mapping":{"<PERSON_1>":"Іваненко П.М.",
#  "<EMAIL_1>":"ivanenko@example.com"},"entities":[...],"lang":"uk"}

curl -s localhost:8000/unmask -H 'Content-Type: application/json' \
  -d '{"text":"Лист для <PERSON_1> і <PERSON_2>","mapping":{"<PERSON_1>":"Іваненко П.М."}}'
# {"text":"Лист для Іваненко П.М. і <PERSON_2>","unknown_labels":["<PERSON_2>"]}
```

To continue a dialog, send the `mapping` from the previous `/mask` response with the next
message. The response returns the updated mapping of the whole dialog:

```bash
curl -s localhost:8000/mask -H 'Content-Type: application/json' \
  -d '{"text":"Передай Ковальчуку Дмитру і Іваненку П.М.","mapping":{"<PERSON_1>":"Іваненко П.М."}}'
# {"text":"Передай <PERSON_2> і <PERSON_1>","mapping":{"<PERSON_1>":"Іваненко П.М.",
#  "<PERSON_2>":"Ковальчуку Дмитру"},"entities":[...],"lang":"uk"}
```

Send the messages of one dialog one after another: parallel requests with the same mapping
can give one new label to two values. A mapping with an invalid label or more than 10 000
entries returns 422.

`lang` is optional and defaults to `uk`; an unsupported language returns 422. Each
language's models are loaded once, on first use, or at startup for the languages in
`MASKA_PRELOAD` (comma-separated, default `uk`).

The image includes the uk_core_news_lg model and is about 1 GB. To run without
Docker, use `uv run maska-serve`. It reads the environment variables `HOST`, `PORT`,
`MASKA_MAX_TEXT` and `MASKA_PRELOAD`.

## LLM demo

```bash
uv sync --all-extras --group model-uk
ant auth login            # or set ANTHROPIC_API_KEY
uv run python examples/llm_demo.py
uv run python examples/llm_demo.py --offline   # no API call, scripted reply
```

The script masks an HR order and sends only the labelled text to the model. It then
checks the reply with `maska.check.check_labels`, which lists the labels kept,
reformatted, invented and unused, and restores the data.

## Limitations

* **Grammatical case after restoring.** The model may write «Шановний <PERSON_1>», which
  becomes «Шановний Ковальчука Дмитра Сергійовича»: the mapping stores a single form.
  v1 does not fix this.
* **Not full anonymization.** See above.
* **Namesakes.** Names that match are treated as one person, in a session across the whole
  dialog. Paired names stay apart, except for forms that are ambiguous in themselves.
* **Continued dialogs** (`masker.session(mapping)` and `mapping` over HTTP) know only what is
  in the mapping:
  * If the first mention of a person was ambiguous («Валентині Сороці»), «Валентин Сорока»
    and «Валентина Сорока» can later get the same label, and `unmask` then restores the
    wrong form or person. A session kept in memory learns from the mentions in between.
  * A label that a user typed, such as `<PERSON_5>`, can later be given to a real person if
    the mapping had not reached that number yet.
* Ukrainian only for now. Plain text only: no files, PDF or OCR.
* Phones: Ukrainian formats only. Addresses: only with a street type word; if the
  street name comes first, a house number is needed too.
* Passport and ID-card numbers have no check digit, so they need a keyword before them:
  «КВ 482913, це мій паспорт» is missed. `Masker(thresholds={"PASSPORT": 0.3})` also masks
  booklet numbers without a keyword, at the cost of more false positives.
* Dates of birth need birth words right next to them: «народився син 04.11.2025» and dates
  written fully in words are missed.
* RNOKPP without a keyword nearby gets a low score. Without such a keyword, a 10-digit
  number starting with 0 is treated as a phone.

## Contributing

Bug reports, missed entities and new recognizers are welcome. Read
[CONTRIBUTING.md](CONTRIBUTING.md) first. The main rule: **never post real personal
data** in issues or pull requests. Report detection gaps that leak data privately, as
described in [SECURITY.md](SECURITY.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).
AI-assisted contributions follow the [AI policy](AI_POLICY.md).

## Development

```bash
uv sync --all-extras --group dev --group model-uk
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

License: [MIT](LICENSE).
