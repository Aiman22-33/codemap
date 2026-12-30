# CodeMap - Development Progress

## Project Overview

CodeMap is a semantic source-code navigator for Python
repositories, developed as a Master's course project.

The project combines static source-code indexing,
semantic retrieval, dependency navigation and optional
source-grounded AI explanations.

## Development History

- 2026-12-25 | beaa7a8 | CodeMap: semantic source-code navigator (indexer, search, navigation, tests, evaluation)
- 2026-12-26 | 5539ac9 | Add Streamlit web interface for CodeMap
- 2026-12-29 | 72021c4 | Add multi-repository management, safe indexing and search filters

## Phase 1 - Core Search and Interface

Status: Completed for current scope

- AST-based Python source-code indexing.
- SQLite database integration.
- Lexical search using FTS5.
- Semantic search using local embeddings.
- Hybrid search using reciprocal rank fusion.
- Symbol inspection.
- Usage detection.
- Impact analysis.
- Streamlit web interface.

Validation: 6 automated core tests passed.

## Phase 2 - Repository Management

Status: Completed for current scope

- Multiple repository registration.
- Independent repository indexes.
- Active repository switching.
- Repository indexing statistics.
- Repository refresh and removal.
- File path and symbol type filters.
- Atomic index replacement.
- File-lock-based concurrency protection.

Validation: 12 cumulative automated tests passed.

Git commit: 72021c4

## Phase 3 - Advanced Navigation and AI

Progress recorded: 2026-12-29

Status: Implementation and testing completed.
Documentation and Git commit in progress.

### Advanced Navigation

- Outgoing dependency detection.
- Probable call resolution.
- Ambiguous call detection.
- Unresolved call detection.
- Graphviz dependency visualization.
- Source file and line references.

### Local Explanation Engine

- Symbol purpose and documentation.
- Function signatures.
- Supporting source code.
- Outgoing dependencies.
- Probable callers.
- Static analysis limitations.

### Gemini Integration

- Model: gemini-3.5-flash-lite.
- Source-grounded prompt construction.
- Explicit external API authorization.
- Sensitive-data screening.
- Citation reference validation.
- Automatic retries for selected server errors.
- Local explanation fallback.
- Token usage and latency monitoring.
- Session-state persistence.

### Repository Validation

| Repository | Files | Symbols | Call edges |
|---|---:|---:|---:|
| Requests | 37 | 807 | 2634 |
| Flask | 83 | 1622 | 3774 |

### Automated Testing

| Category | Passed |
|---|---:|
| Core functionality | 6 |
| Repository management | 6 |
| Advanced navigation and explanation | 10 |
| Citation validation | 21 |
| Security screening | 14 |
| Gemini integration | 12 |
| Total | 69 |

Latest verified result:

    69 passed in 4.85s

Test environment:

- Google Colab
- Python 3.13.18
- pytest 9.2.0

### Preliminary AI Evaluation

Test symbol: Session.request

| Metric | Initial | Integrated | Streamlit |
|---|---:|---:|---:|
| Latency (seconds) | 7.318 | 11.093 | 8.801 |
| Total tokens | 4290 | 4197 | 4132 |
| Unique citations | 27 | 21 | 16 |
| Unsupported citations | 0 | 0 | 0 |
| Citation validity | 100% | 100% | 100% |

Mean generation latency: 9.071 seconds.

These results represent three runs on one symbol,
not a comprehensive AI evaluation.

### Manual Testing

- Live Gemini generation: Passed.
- Citation metrics display: Passed.
- Token usage display: Passed.
- Session-state persistence: Passed.
- Standalone local mode: Passed.
- Missing API key fallback: Passed.
- Dependency visualization: Passed.

## Current status

Phase 6 was published at [88c742e](https://github.com/Aiman22-33/codemap/commit/88c742e) on feature/ui-development. See the [evaluation](docs/evaluation/README.md) and Phase 7 working-tree checks below.

## 2026-12-29 — Phase 4: Saved Investigations and Feedback

### Objective

Implement persistent investigation notebooks and a feedback
system to support repeatable source-code exploration.

### Completed Implementation

- Created SQLite investigation and feedback database.
- Implemented investigation creation, retrieval, editing
  and deletion.
- Added unique investigation identifiers.
- Implemented repository-specific investigation filtering.
- Added persistent investigation history.
- Implemented optional ratings and helpfulness assessments.
- Added written feedback comments.
- Implemented aggregated feedback statistics.
- Added cascading feedback deletion.
- Integrated Saved Investigations into the Streamlit UI.
- Added JSON export and JSON preview functionality.
- Improved investigation selection using unique short IDs.
- Updated README documentation.

### Files Created

- codemap/investigation_db.py
- codemap/investigation_manager.py
- codemap/feedback_manager.py
- codemap/investigation_ui.py
- tests/test_investigation_manager.py
- tests/test_feedback_manager.py

### Files Modified

- app.py
- README.md
- PROGRESS.md

### Live Functional Validation

The Requests repository was used to validate the
investigation workflow.

- Search query: How does the library send HTTP requests?
- Search mode: Hybrid
- Selected symbol: Session.request
- Source reference: src/requests/sessions.py:557-653

Successfully verified:

- Investigation creation and retrieval.
- Editing investigation titles and notes.
- Feedback submission.
- Rating and helpfulness calculations.
- JSON generation and direct Colab download.
- Investigation deletion.
- Preservation of unrelated investigation records.
- Database persistence across manager instances.

### Feedback Validation Results

| Metric | Result |
|---|---:|
| Feedback records | 2 |
| Numerical ratings | 1 |
| Average rating | 5.0/5 |
| Helpful responses | 2 |
| Helpfulness rate | 100% |

These results are functional test data, not an
independent user satisfaction evaluation.

### Automated Testing

| Test category | Passed |
|---|---:|
| Existing regression tests | 69 |
| Investigation manager tests | 20 |
| Feedback manager tests | 25 |
| Total | 114 |

Final regression test:

- Passed: 114
- Failed: 0
- Execution time: 7.82 seconds
- Test pass rate: 100%

### Technical Decisions

- SQLite provides lightweight local persistent storage.
- UUID identifiers distinguish investigations with
  duplicate titles.
- Foreign key constraints support cascading deletion.
- Optional ratings are excluded from average rating
  calculations when unanswered.
- Unanswered helpfulness assessments are excluded
  from helpfulness percentage calculations.
- Temporary databases isolate automated tests from
  actual saved investigations.
- JSON preview provides an alternative to browser
  downloads.

### Known Limitations

- Streamlit downloads initially failed in Google Colab.
- Direct Colab JSON export was successfully verified.
- JSON preview was implemented as a fallback.
- Browser download reliability requires further validation.
- Saved investigations do not capture complete search
  result snapshots.
- Source references are not yet revision-aware.
- Local database files may be lost after a Colab
  runtime reset.
- Automated tests do not represent full code coverage.

### Phase 4 Status

- Implementation: Complete
- Backend automated testing: Complete
- Core live functional testing: Complete
- Documentation: Complete
- Browser download reliability: Further validation required
- Final security review: Passed (9 files scanned, 0 sensitive findings, 0 blocked files)
- Published at e7f67cd.

## 2026-12-29 — Phase 5: Incremental Indexing and Robustness

### Objective

Improve CodeMap's indexing efficiency, repository revision
tracking, source freshness validation and system reliability.

### Completed Development Activities

- [x] Existing indexing architecture inspection.
- [x] SHA-256 file hashing and metadata collection.
- [x] Added, modified, deleted and unchanged file detection.
- [x] Persistent file metadata storage.
- [x] Incremental symbol and call edge operations.
- [x] Incremental indexing engine.
- [x] Legacy index compatibility.
- [x] Embedding reuse and regeneration.
- [x] Repository revision tracking.
- [x] Source freshness and citation validation.
- [x] Repository manager integration.
- [x] Streamlit repository health interface.
- [x] Performance benchmarking.
- [x] Benchmark visualization and evidence export.
- [x] Automated robustness testing.
- [x] Complete regression verification.
- [x] README documentation.
- [ ] Final security review and GitHub publication.

### Implementation Modules

| Module | Responsibility |
|---|---|
| file_metadata.py | File hashing and metadata collection |
| change_detector.py | Repository change detection |
| metadata_store.py | Persistent indexing metadata |
| index_operations.py | Incremental database operations |
| incremental_indexer.py | Incremental indexing orchestration |
| revision_tracker.py | Git and content revision tracking |
| source_freshness.py | Source and citation freshness validation |
| repository_health_ui.py | Repository health visualization |

Existing modules updated:

- app.py
- codemap/repository_manager.py

### Live Functional Verification

The incremental indexing workflow was tested using
the Requests and Flask repositories.

Verified functionality includes:

- Initial full repository indexing.
- Unchanged repository refresh.
- Incremental file addition.
- Incremental file modification.
- Incremental file deletion.
- Detection of outdated source references.
- Restoration of source freshness after refresh.
- Restriction of AI generation when source is outdated.
- Preservation of unchanged embeddings.
- Removal of stale indexed symbols.
- Recovery after invalid Python syntax.

### Performance Benchmark Results

| Repository | Files | Symbols | Call edges | Index size |
|---|---:|---:|---:|---:|
| Requests | 37 | 807 | 2634 | 3.76 MiB |
| Flask | 83 | 1622 | 3774 | 6.24 MiB |

#### Median Indexing Duration

| Operation | Requests | Flask |
|---|---:|---:|
| Full indexing | 134.1231 s | 225.0979 s |
| Unchanged refresh | 0.2422 s | 0.2280 s |
| File addition | 0.1725 s | 0.2160 s |
| File modification | 0.1632 s | 0.2314 s |
| File deletion | 0.1591 s | 0.2262 s |

#### Observed Median Speedup

| Operation | Requests | Flask |
|---|---:|---:|
| Unchanged refresh | 553.77x | 987.27x |
| File addition | 777.53x | 1042.12x |
| File modification | 821.83x | 972.77x |
| File deletion | 843.01x | 995.13x |

These speedups describe the measured benchmark workloads.
They are not general performance guarantees.

#### Median Search Latency

| Search mode | Requests | Flask |
|---|---:|---:|
| Lexical | 0.717 ms | 0.779 ms |
| Semantic | 33.564 ms | 48.823 ms |
| Hybrid | 35.128 ms | 49.614 ms |

### Benchmark Evidence

A total of 206 performance measurements were recorded:

- Full indexing: 6 runs.
- Unchanged refresh: 20 runs.
- Incremental indexing: 30 runs.
- Search latency: 150 runs.

Benchmark artifacts:

- 9 CSV files.
- 6 performance charts.
- 1 performance evaluation report.
- 1 benchmark metadata file.

Location:

    docs/benchmarks/

Report:

[Performance Evaluation](docs/benchmarks/PERFORMANCE_REPORT.md)

### Automated Testing Results

| Test category | Passed |
|---|---:|
| Existing regression tests | 114 |
| File metadata | 18 |
| Change detection | 14 |
| Metadata storage | 20 |
| Index operations | 20 |
| Incremental indexing | 20 |
| Revision tracking | 23 |
| Source freshness | 31 |
| Repository manager integration | 20 |
| Total | 280 |

Phase 5 added 166 automated tests.

Final combined regression result:

    280 passed in 27.11s
    Return code: 0
    All tests passed: True

Total subprocess execution time: 31.98 seconds.

All tests passed in the tested Google Colab environment.

### Technical Decisions

- SHA-256 content hashes are used instead of relying
  exclusively on file modification timestamps.
- Incompatible legacy indexes are rebuilt rather than
  assigning current hashes to potentially outdated data.
- File renames are represented as deletion and addition.
- Unchanged embeddings are reused.
- Temporary databases and atomic replacement protect the
  existing index during indexing failures.
- Fresh Python subprocesses are used for regression
  verification to avoid stale Colab module imports.
- Benchmark measurements and raw evidence are retained
  alongside the implementation.

### Known Limitations and Outstanding Work

- Historical saved investigations require revision-specific
  citation snapshots.
- Git operations require further security hardening.
- The original CLI indexing workflow still requires
  incremental indexing integration.
- Standalone benchmark automation remains pending.
- Benchmark workloads use two repositories and small
  synthetic source changes.
- Full and incremental benchmark conditions were not
  completely identical.
- Static dependency resolution remains approximate.
- Source freshness validation does not establish semantic
  correctness of AI explanations.
- Passing tests does not establish complete security
  or full code coverage.
- Large repository and concurrency stress testing
  remain outstanding.

### Git Publication Status

Phase 3 and Phase 4 changes have previously been committed
and pushed to the feature/ui-development branch.

Phase 5 implementation, testing and benchmark evidence
are complete locally.

Final pre-commit security and file review completed.

- Total files reviewed: 37.
- Text files scanned: 31.
- Python syntax checks: 18.
- JSON validation checks: 1.
- Benchmark artifacts verified: 17.
- Issues detected: 0.
- Private workspace files excluded by Git.
- Security and file review passed: True.

The review is heuristic and does not establish complete
security or production readiness.

Phase 5 published at a6cc29f.

## Phase 6 — Comprehensive technical evaluation

- Froze 72 questions and 132 AI-assisted labels across Click, HTTPX and Jinja. Independent human review was not performed.
- Ran 216 searches. Semantic Hit@10 was 77.78% and hybrid Hit@1 was 40.28%.
- Generated 15 Gemini explanations. Replayed saved responses using the revised grouped-reference parser. All 15 passed location checks after the change, up from five. Factual accuracy remains a separate question.
- Verified 285 regression tests and seven subtests in Colab after the parser change.
- Completed 12 of 15 workflows without fallback. Of 150 checks, 147 passed and three failed at retrieval. Test feedback was synthetic.
- Preserved the original measurements alongside the replay and added reproducible charts and a workflow report.

### Remaining work

Prepare the final academic submission. Further evaluation should cover independent relevance judgments, browser usability and class-aware caller matching.

## 2026-12-30 — Phase 7 integration and demonstration

Joseph Sudheer Kongara applied the Phase 7 update in Colab and ran the regression and Streamlit checks. This entry records observed work. Additional contributions and issue links still need team confirmation.

### Changes and recovery

- Added folder-scoped search, 12-line previews, persistent results, match ratings and JSON export. Imported static relationships now accompany the guided trace. The managed index format advanced to 3.
- Added source-size and count limits, configurable exclusions and a saved Python fingerprint for investigations. See the [feature guide](docs/phase7_features.md).
- Two initial regression failures came from a missing FastEmbed installation. Restoring requirements resolved them. The full Colab run passed 298 tests and seven subtests in 39.00 seconds.
- The Streamlit health endpoint returned 200 while the browser connection failed. Logs showed a disallowed WebSocket origin. Setting the browser server address to the current Colab proxy hostname restored the embedded app on port 8502.

### Manual demonstration evidence

| Check | Observed outcome |
|---|---|
| Initial import | Four files, five symbols, five call edges and five embeddings in 1.645 seconds |
| Hybrid checkout question | checkout ranked first at shop/orders.py lines 8–11. A synthetic 5/5 rating was saved and the result remained visible. |
| Package filter | The payments folder returned only process_payment and validate_payment. |
| Trace | Followed checkout into payments/gateway.py. The two-step explanation identified validate_payment and left the built-in sum unresolved. The import appeared at shop/orders.py line 2. |
| Incremental refresh | Editing one return string without changing line count reindexed one file and generated two embeddings in 0.312 seconds. Three files were reused. |
| Saved investigation | The original fingerprint matched before the edit. After refresh, CodeMap warned that indexed content changed and retained payments/gateway.py lines 6–10. |

These observations cover a disposable demonstration repository. A repository-wide change warning does not identify which reference changed. The timings are single observations. The Phase 6 evaluation remains a separate historical measurement.

### Remaining work

Verify the final staged files, remote tags, team attribution and release evidence. Record any further live failure-recovery and removal checks separately. Independent usability testing and independent relevance review remain outstanding. See the [changelog](CHANGELOG.md) for proposed milestones.
