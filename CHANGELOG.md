# CodeMap changelog

The version labels below are proposed milestone mappings. Check the remote tags before publishing. Dates refer to development evidence.

## Unreleased — v1.0 candidate · 30 December 2026

- Added package-folder filters, source previews, local per-match ratings and query-specific JSON export.
- Added static imports, guided two-step call tracing and interactive definition selection. Static matching can produce incorrect candidates.
- Added configurable exclusions and Python source limits. Saved investigations now compare repository fingerprints.
- Added 13 tests, the architecture guide, demo, retrospective proposal, backlog, contributor evidence and cost assumptions.
- Upgrade by backing up the private workspace and refreshing managed indexes once for format 3. Prior investigation records without a fingerprint remain unverified.

Run `python -m pytest -q` and follow the [demo](docs/demo.md). The working tree passed 298 tests and seven subtests in Colab. Publication and final team attribution remain open.

## Evaluation and performance · 29 December 2026

- [a6cc29f](https://github.com/Aiman22-33/codemap/commit/a6cc29f) added incremental refresh, revision tracking, freshness checks and performance evidence.
- [88c742e](https://github.com/Aiman22-33/codemap/commit/88c742e) added multi-repository evaluation and corrected grouped citation handling. Verify saved results with `python docs/evaluation/verify.py` at that revision.

## Integrated workflow · proposed v0.2 · 26–29 December 2026

[5539ac9](https://github.com/Aiman22-33/codemap/commit/5539ac9) introduced Streamlit. [72021c4](https://github.com/Aiman22-33/codemap/commit/72021c4) added repository management. [b24289c](https://github.com/Aiman22-33/codemap/commit/b24289c) introduced explanations and citation checks. [e7f67cd](https://github.com/Aiman22-33/codemap/commit/e7f67cd) added persistent investigations, feedback and JSON export.

Reproduce in a separate checkout at `e7f67cd`. Install that revision’s requirements and run `python -m pytest -q`. The recorded suite passed 114 tests. Launch `python -m streamlit run app.py`, index a sample repository, save an investigation and inspect its exported JSON.

## Feasibility baseline · proposed v0.1 · 25 December 2026

[beaa7a8](https://github.com/Aiman22-33/codemap/commit/beaa7a8) introduced AST indexing, SQLite search, semantic ranking, CLI navigation, tests and a Requests benchmark.

Reproduce in a separate checkout at `beaa7a8`. Install that revision’s requirements, run `python -m pytest -q` and inspect `python -m codemap.cli --help` for indexing, search and navigation commands. Model download access may be required.
