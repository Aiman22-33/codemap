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

## Phase 4 - Saved Investigations and Feedback

Status: Pending

- Save investigation sessions.
- Store search queries and selected symbols.
- Save source references.
- Add investigation history.
- Add user feedback.
- Support investigation retrieval and deletion.
- Export investigation results.

## Phase 5 - Incremental Indexing and Robustness

Status: Pending

- Detect changed files.
- Detect deleted and renamed files.
- Update affected symbols and call relationships.
- Invalidate stale index entries.
- Track repository revisions and file hashes.
- Improve repository ingestion safeguards.
- Handle large files and indexing failures.
- Add package-level search filters.

## Phase 6 - Comprehensive Evaluation

Status: Pending

- Expand evaluation to at least 60 queries.
- Evaluate multiple repositories.
- Establish independently reviewed relevance labels.
- Compare lexical, semantic and hybrid retrieval.
- Measure Recall@K and MRR.
- Measure query latency and indexing time.
- Measure disk usage.
- Evaluate citation validity and factual grounding.
- Document failure cases.
- Evaluate end-to-end user workflows.
- Conduct usability testing where practical.

## Phase 7 - Final Documentation and Submission

Status: Pending

- Complete project proposal documentation.
- Finalize README and architecture diagrams.
- Document installation and reproducibility.
- Prepare final evaluation results.
- Prepare project report.
- Prepare presentation and demonstration.
- Review GitHub branches and pull requests.
- Create required release tags.

## Known Limitations

- Static call resolution is approximate.
- Dynamic runtime dispatch may not be resolved.
- Incremental indexing is not yet implemented.
- Sensitive-data screening is heuristic.
- Citation validity does not guarantee factual accuracy.
- External API latency and availability may vary.
- Comprehensive revision-aware citations are pending.
- Full retrieval and usability evaluations are pending.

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
- Git commit and push: Pending

### Next Phase

Phase 5 — Incremental Indexing and Robustness

Planned work:

- File content hashing.
- Detection of added, modified and deleted files.
- Incremental index updates.
- Stale symbol and embedding removal.
- Repository revision tracking.
- Source reference freshness validation.
- Indexing performance measurements.
- Robustness and failure recovery testing.
