# Evaluation sets

One annotated set per language: `eval/<lang>/dataset.jsonl`.

```bash
uv run python eval/evaluate.py --lang uk [--no-ner] [--presidio] [--errors]
```

Each line is `{"id", "genre", "text"}`, and entities are marked inline:

```
Погоджує {{PERSON|Іваненко П.М.}}, {{EMAIL|ivanenko@example.com}}
```

| Language | File | Fragments | Entities |
|---|---|---|---|
| Ukrainian | `uk/dataset.jsonl` | 109 | 190 |

## All data is invented

Names, addresses and numbers are made up for these sets:

- e-mail addresses use the reserved `example.*` domains;
- card numbers are public test numbers;
- national ID numbers and IBANs were generated to pass their check digits;
- phone numbers were made up. Ukraine has no reserved fictional range, so a number
  may happen to exist; it is not linked to the name next to it.

Any match with a real person is a coincidence. If you think a fragment matches your
own data, open an issue or a private report and it will be replaced.

## Annotation rules (all languages)

- `PERSON`: the full mention, initials included, without titles or forms of address
  («пане», «директор»). A street named after a person is part of `ADDRESS`.
- `ADDRESS`: from the postcode or city (if they are part of the same address) to the
  flat or office number. A city on its own is not annotated.
- `BIRTHDATE`: the date or the year only, without «р.н.» or «року». Other dates are not
  annotated.
- Company e-mails and phones are annotated too: maska masks all of them.
- Fragments with no entities are kept on purpose; they measure false positives.
- Each set covers several genres: contracts, official orders, letters, chats.

## Bias

The same person wrote the Ukrainian set and the detection rules, so the scores are
optimistic. A held-out set written by someone else is the most useful contribution here.
