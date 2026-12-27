# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- `default_recognizers` moved to `maska.pipeline`. The old import from
  `maska.recognizers` still works but raises a `DeprecationWarning`.
- Internals: the label format lives in `maska.labels`, merging of name forms in
  `maska.persons`; `maska.recognizers` no longer depends on `maska.languages`.

### Fixed

- A capitalized word right after «провулок», «шосе», «узвіз», «майдан(у/і)», «мкр.»,
  «набережної» is no longer taken for a person's name. The name and
  address recognizers now share one list of street words.
- «площею» (instrumental of «площа») is recognized as a street word, so
  «площею Ринок, буд. 5» is found as an address.

## [0.1.0] - 2026-12-27

### Added

- `Masker.mask()` / `Masker.unmask()` with labels like `<PERSON_1>`; same value, same label.
- Multilingual design: `Masker(lang=..., countries=...)`, a language registry
  (`maska.languages`), a country registry (`maska.recognizers.countries`), one extra
  and one evaluation set per language, and a `lang` field in the HTTP API.
  Ukrainian (`uk`, country `UA`) is the first language.
- Recognizers: e-mail, Ukrainian phone, IBAN (mod 97), RNOKPP (check digit), payment
  card (Luhn), street address, person names (initials patterns, pymorphy3 tags, spaCy NER).
- Overlap resolution: score threshold, the longer span wins.
- Grammatical case merging for names via pymorphy3 lemmas.
- Labels already present in the input are skipped when numbering.
- `check_labels()` to see what an LLM did with the labels.
- Stateless FastAPI service (`/mask`, `/unmask`, `/health`) and Docker image.
- Evaluation set of 82 fictional fragments and a comparison with Presidio.
- LLM demo script.

[Unreleased]: https://github.com/Nryyy/maska/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Nryyy/maska/releases/tag/v0.1.0
