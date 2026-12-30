# CodeMap team contributions

## Team members

| Submission name | Git author | Contributions and planned work |
|---|---|---|
| Aiman Sadhik | Aiman | Built the original command-line navigator and initial evaluation. |
| Kongara Josephsudheer | Joseph Sudheer Kongara | Developed the web application, extended indexing and navigation, and integrated the evaluation and documentation. |
| Lalith Bhushan Mandhadapu | Unconfirmed | **Proposed role** — Test the payment demo and document the results for the presentation. |

## Proposed demo checks for Lalith Bhushan Mandhadapu

1. Trace `checkout` to `process_payment` and `validate_payment`. Record the file and line shown for each function.
2. Filter results to the `payments` package and check that both payment functions appear.
3. Save an investigation, edit the payment message and refresh the index. Check that one file is reindexed and the saved investigation displays a revision warning.

Record the date, actual results and any failures in the [demo guide](demo.md). Include a screenshot of the revision warning in the presentation.

## Development history

| Date | Git author | Commit | Technical contribution |
|---|---|---|---|
| 2026-12-25 | Aiman | [beaa7a8](https://github.com/Aiman22-33/codemap/commit/beaa7a8) | Established the indexer, search, navigation, tests and initial evaluation. |
| 2026-12-26 | Joseph Sudheer Kongara | [5539ac9](https://github.com/Aiman22-33/codemap/commit/5539ac9) | Added the Streamlit interface for exploring Python code. |
| 2026-12-29 | Joseph Sudheer Kongara | [72021c4](https://github.com/Aiman22-33/codemap/commit/72021c4) | Added multi-repository management, indexing safeguards and search filters. |
| 2026-12-29 | Joseph Sudheer Kongara | [b24289c](https://github.com/Aiman22-33/codemap/commit/b24289c) | Extended call navigation and added Gemini explanations, citation validation and security tests. |
| 2026-12-29 | Joseph Sudheer Kongara | [e7f67cd](https://github.com/Aiman22-33/codemap/commit/e7f67cd) | Added persistent investigations, feedback management and JSON export. |
| 2026-12-29 | Joseph Sudheer Kongara | [a6cc29f](https://github.com/Aiman22-33/codemap/commit/a6cc29f) | Added incremental indexing, revision tracking, source freshness checks and performance benchmarks. |
| 2026-12-29 | Joseph Sudheer Kongara | [88c742e](https://github.com/Aiman22-33/codemap/commit/88c742e) | Evaluated retrieval across repositories, revised grouped citation handling and benchmarked end-to-end workflows. |
| 2026-12-30 | Joseph Sudheer Kongara | [3f36e20](https://github.com/Aiman22-33/codemap/commit/3f36e20) | Added architecture tracing, package filtering, result ratings, revision-aware investigations, tests and final documentation. |

On 30 December 2026, Kongara Josephsudheer merged seven development commits into `main` through [pull request #1](https://github.com/Aiman22-33/codemap/pull/1). The [v1.0 release](https://github.com/Aiman22-33/codemap/releases/tag/v1.0) points to `3f36e20`. The merge commit is [1216306](https://github.com/Aiman22-33/codemap/commit/1216306).

## Evidence and limits

The [performance report](benchmarks/PERFORMANCE_REPORT.md) and [technical evaluation](evaluation/README.md) document measured outcomes. The [progress log](../PROGRESS.md) describes the development sequence. Commit counts and line totals cannot establish effort percentages because the repository includes generated rankings, charts and reports.

Git history may omit pair programming, reviews and other work outside version control.
