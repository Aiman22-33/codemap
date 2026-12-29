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
