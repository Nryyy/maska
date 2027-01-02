# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- AI policy for contributions (`AI_POLICY.md`).
- `PASSPORT`: Ukrainian passport booklet and ID-card numbers, when a keyword precedes them (#7).
- Addresses with the street name before the street type: «Оболонському просп., 21» (#8).
- Vocative first names without context, next to a comma or before «!»: «Богдане, …»,
  «Привіт, Богдане», «Ромо!» (#9).
- `BIRTHDATE`: dates and years of birth, when birth words stand right next to them (#10).
- Dialogs: `Masker.session()` keeps labels the same across messages, and
  `Masker.session(mapping)` continues a saved dialog. `POST /mask` accepts an optional
  `mapping` for the same purpose.

### Fixed

- Names after a word that only ends like «с.», «м.» or «АТ» («час. Дмитре», «адвокат
  Іваненко П.М.») are no longer skipped.
- Paired male and female names («Петренко Валентин» and «Петренко Валентина») no longer
  share a label, which made `unmask()` restore the wrong person. Ambiguous forms may now
  get a separate label. Languages can set `name_lemmas` to read the words of a name together.
- HTTP validation errors no longer echo the keys of `mapping`.

## [0.1.0] - 2026-12-27

### Added

- `Masker.mask()` / `Masker.unmask()` with labels like `<PERSON_1>`; same value, same label.
- Multilingual design: `Masker(lang=..., countries=...)`, a language registry
  (`maska.languages`), a country registry (`maska.recognizers.countries`), one extra
  and one evaluation set per language, and a `lang` field in the HTTP API.
  Ukrainian (`uk`, country `UA`) is the first language.
- Recognizers: e-mail, Ukrainian phone, IBAN (mod 97), RNOKPP (check digit), payment
  card (Luhn), street address, person names (initials patterns, pymorphy3 tags, spaCy NER).
- `maska.pipeline.default_recognizers()` to build the recognizer set for a language and
  countries, e.g. to add your own recognizers to it.
- Overlap resolution: score threshold, the longer span wins.
- Grammatical case merging for names via pymorphy3 lemmas.
- Labels already present in the input are skipped when numbering.
- `check_labels()` to see what an LLM did with the labels.
- Stateless FastAPI service (`/mask`, `/unmask`, `/health`) and Docker image.
- Evaluation set of 82 fictional fragments and a comparison with Presidio.
- LLM demo script.

[Unreleased]: https://github.com/Nryyy/maska/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Nryyy/maska/releases/tag/v0.1.0
