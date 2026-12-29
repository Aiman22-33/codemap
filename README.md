# CodeMap — Semantic Source-Code Navigator

CodeMap is a local-first code navigation tool for Python repositories. It indexes a codebase with an AST-based symbol extractor, stores symbols/call-edges/FTS5/embeddings in SQLite, and exposes lexical, semantic, and hybrid search plus call-graph navigation (`show`, `usages`, `impact`) through a CLI.

Master's course project — Software Engineering / Code Intelligence.

## Features

- **AST indexing** of functions, async functions, classes and nested qualnames (Tree-sitter/LSP not required)
- **Call graph** edges from function bodies (`self.foo`, `g.greet`, `pkg.func`, `print`)
- **Lexical search** with SQLite FTS5 (BM25 weighting, identifier-aware tokenisation)
- **Semantic search** with local embeddings (`BAAI/bge-small-en-v1.5` via `fastembed`, no API keys)
- **Hybrid search** using Reciprocal Rank Fusion (RRF), with configurable semantic weight
- **Progressive disclosure**: `show` prints signature + docstring by default, `--full` prints source
- **Navigation**: `usages` (probable call sites) and `impact` (transitive callers, test detection, `--no-tests`)
- **Evaluation harness** producing Hit@1 / Hit@5 / MRR / latency tables

## Architecture

```
Repository (*.py)
      │
      ▼
AST indexer (codemap/indexer.py)
  ├─ symbols: qualname, kind, signature, docstring, source, lines
  ├─ edges:   call edges (dst_name, line)
  ├─ FTS5:    name, qualname, docstring, source
  └─ embeddings: BAAI/bge-small-en-v1.5 (fastembed)
      │
      ▼
SQLite database (.db)
      │
      ▼
Search / Navigation (codemap/search.py, codemap/navigation.py)
  ├─ lexical  (BM25 over FTS5)
  ├─ semantic (cosine similarity over embeddings)
  ├─ hybrid   (RRF fusion, weighted)
  ├─ usages / impact (name-based call-graph matching)
      │
      ▼
CLI (codemap/cli.py)
```

## Requirements

- Python 3.10–3.12 (tested on 3.12)
- Dependencies in `requirements.txt`: `typer`, `rich`, `numpy`, `fastembed`, `pytest`

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

The first indexing run downloads the embedding model (~130 MB) and caches it locally.

## Usage

Index a repository:

```bash
python -m codemap index repos/requests --db dbs/requests.db
```

Search (default mode is `hybrid`):

```bash
python -m codemap search "send an HTTP request with a timeout" --mode semantic --db dbs/requests.db
python -m codemap search "send an HTTP request with a timeout" --mode hybrid   --db dbs/requests.db
python -m codemap search "send an HTTP request with a timeout" --mode lexical  --db dbs/requests.db
```

Progressive disclosure (`show`):

```bash
python -m codemap show Session.request --db dbs/requests.db          # signature + docstring
python -m codemap show Session.request --full --db dbs/requests.db   # full source
```

Call-graph navigation:

```bash
python -m codemap usages Session.request --no-tests --db dbs/requests.db
python -m codemap impact Session.request --depth 2 --no-tests --db dbs/requests.db
```

Example `usages Session.request --no-tests` output (requests v2.32.3):

```
request          src/requests/api.py:59        session.request
Session.get      src/requests/sessions.py:602  self.request
Session.options  src/requests/sessions.py:613  self.request
Session.head     src/requests/sessions.py:624  self.request
Session.post     src/requests/sessions.py:637  self.request
Session.put      src/requests/sessions.py:649  self.request
Session.patch    src/requests/sessions.py:661  self.request
Session.delete   src/requests/sessions.py:671  self.request
```

## Evaluation

**Setup**

- Repository: `psf/requests` @ `v2.32.3`
- Index: **36 files, 753 symbols, 2,526 call edges**
- Queries: **17** natural-language navigation queries with known target qualnames (`eval/queries_requests.json`)
- Metric: is the target in top-K (K = 1, 5, 10), MRR, average query latency after model warm-up
- Embedding model: `BAAI/bge-small-en-v1.5`

**Results**

| Mode | Hit@1 | Hit@5 | MRR | Avg latency (ms) |
|---|---|---|---|---|
| Lexical | 41.2% | 58.8% | 0.506 | 0.4 |
| Semantic | 70.6% | 94.1% | 0.814 | 4.0 |
| Hybrid (1:1) | 58.8% | 94.1% | 0.688 | 4.3 |
| Hybrid (sem×2) | 58.8% | 94.1% | 0.716 | 4.2 |
| Hybrid (sem×3) | 58.8% | 94.1% | 0.740 | 4.2 |

**Key findings**

- Semantic retrieval substantially outperforms lexical BM25 on natural-language queries (Hit@1 41.2% → 70.6%, MRR 0.506 → 0.814).
- Hybrid RRF recovers Hit@5 to 94.1%, matching semantic recall while keeping exact-identifier lexical matches available.
- Weighted RRF improves MRR monotonically as semantic weight increases (ablation: 0.688 → 0.716 → 0.740).
- Unweighted hybrid underperforms semantic-only on Hit@1 on this corpus because the repository's test files dominate lexical matches; a source-over-test boost or query-adaptive weighting is future work.
- Latency: lexical sub-millisecond; semantic/hybrid ~4 ms per query on 753 symbols on local CPU.

Reproduce:

```bash
git clone --depth 1 --branch v2.32.3 https://github.com/psf/requests.git repos/requests
python -m codemap index repos/requests --db dbs/requests.db
python eval/run_eval.py --db dbs/requests.db --queries eval/queries_requests.json
```

Evaluation outputs are saved to `eval/results_requests.json` and `eval/results_requests.txt`.

## Tests

```bash
python -m pytest -q
```

Latest verified result: 69 passed in 4.85s.

## Project structure

```
codemap/
  db.py          SQLite schema + connection
  indexer.py     AST extractor + indexing pipeline
  embeddings.py  local embedding model wrapper
  search.py      lexical / semantic / hybrid search (RRF)
  navigation.py  symbol lookup, usages, impact
  cli.py         Typer CLI
tests/
  test_core.py   pytest unit tests
eval/
  queries_requests.json  labeled queries
  run_eval.py            evaluation harness
```

## Limitations and future work

- **Call resolution is name-based** (no LSP/type inference), so `usages` and `impact` are reported as *probable* call sites. `Session.request` matching avoids common false positives via case-sensitive matching and generic-name filtering, but interface/dispatch cases remain approximate.
- **Python only**; multi-language support would require Tree-sitter or LSP backends.
- **Static corpus, full re-index**: incremental indexing on changed files is future work.
- **Test-heavy corpora bias lexical/hybrid**: ranking could boost non-test source files or use query-adaptive fusion weights.
- No MCP / editor integration yet; CLI and Streamlit are the current interfaces.


## Streamlit Interface and Repository Management

CodeMap provides an interactive Streamlit interface
for exploring Python repositories.

### Launch the application

    pip install -r requirements.txt
    streamlit run app.py

### Supported features

- Register and index multiple Python repositories.
- Switch between independently indexed repositories.
- Lexical, semantic and hybrid search.
- Filter by file path and symbol type.
- Display repository indexing statistics.
- Inspect functions, classes and source references.
- Find probable function usages and callers.
- Perform transitive impact analysis.
- Refresh indexes after source changes.
- Remove indexes without deleting source code.
- Protect existing indexes during failed indexing.
- Serialize repository modifications using file locking.

### Repository management validation

The interface was manually tested using Requests,
Flask and a temporary Calculator repository.

Automated testing includes 12 passing tests covering
core functionality and repository management.

### Run automated tests

    python -m pytest -v

### Current limitations

- Repository refresh performs full re-indexing.
- Incremental indexing is not yet implemented.
- Call relationships are approximate and name-based.
- Registry concurrency testing is limited.
- The workspace is stored locally.

## Phase 3 - Advanced Navigation and AI Explanations

### Advanced Navigation

- Outgoing dependency detection.
- Probable, ambiguous and unresolved call classification.
- Graphviz dependency visualization.
- Source file and line references.
- Local source-grounded symbol explanations.

### Gemini Integration

Default model: gemini-3.5-flash-lite.

- Source-grounded AI explanations.
- Retrieval-augmented generation.
- Explicit user authorization.
- Sensitive-data screening.
- Citation validation.
- Automatic retries for selected server errors.
- Local fallback when AI generation fails.
- Token usage and latency measurements.
- Session-state persistence.

### Launch Application

    pip install -r requirements.txt
    streamlit run app.py

Gemini is optional. Configure the GEMINI_API_KEY
environment variable for AI explanations.

Never commit API keys to GitHub.

### Architecture

    Python Repository
           |
       AST Indexer
           |
     SQLite Database
           |
    Search and Navigation
           |
    Source Evidence Retrieval
           |
           +-- Local Explanation
           |
           +-- Gemini Explanation
                   |
                   +-- User Authorization
                   +-- Security Screening
                   +-- Prompt Construction
                   +-- AI Generation
                   +-- Citation Validation
                   +-- Local Fallback

### Indexed Repository Snapshots

| Repository | Files | Symbols | Call edges | Index size |
|---|---:|---:|---:|---:|
| Requests | 37 | 807 | 2634 | 3.74 MB |
| Flask | 83 | 1622 | 3774 | 6.22 MB |

These snapshots differ from the original retrieval benchmark.

### Preliminary AI Evaluation

Test symbol: Session.request

| Metric | Initial | Integrated | Streamlit |
|---|---:|---:|---:|
| Latency (seconds) | 7.318 | 11.093 | 8.801 |
| Input tokens | 3494 | 3494 | 3494 |
| Output tokens | 796 | 703 | 638 |
| Total tokens | 4290 | 4197 | 4132 |
| Unique citations | 27 | 21 | 16 |
| Unsupported citations | 0 | 0 | 0 |
| Citation validity | 100% | 100% | 100% |

Mean generation latency: 9.071 seconds.

These preliminary results represent repeated tests
of one symbol, not a comprehensive benchmark.

### Automated Testing

    python -m pytest -v

Latest verified result (2026-12-29):

    69 passed in 4.85s

| Test category | Passed |
|---|---:|
| Core functionality | 6 |
| Repository management | 6 |
| Advanced navigation and explanation | 10 |
| Citation validation | 21 |
| Security screening | 14 |
| Gemini integration | 12 |
| Total | 69 |

Test environment: Python 3.13.18.

Gemini integration tests use mocked API responses.

### Manual Interface Verification

- Live Gemini generation.
- Citation and token metrics.
- Session-state persistence.
- Standalone local explanations.
- Automatic fallback with missing API credentials.
- Dependency graph visualization.

### New Phase 3 Modules

| File | Purpose |
|---|---|
| visualization.py | Dependency graphs |
| explanation.py | Local explanations |
| prompt_builder.py | Source-grounded prompts |
| llm_explanation.py | Gemini integration |
| citation_validator.py | Citation checks |
| security.py | Sensitive-data screening |

### Security and Privacy

Repository indexing uses static AST parsing.

External AI generation requires user authorization.
Known credential patterns are screened before transmission.

Only share repository evidence with external services
when authorized to do so.

### Current Limitations

- Static call resolution is approximate.
- Citation validity does not guarantee factual accuracy.
- Sensitive-data screening is heuristic.
- External API availability may vary.
- Session persistence is limited to the active session.
- Repository refresh performs full re-indexing.
- Comprehensive revision-aware citations are pending.

### Future Work

- Saved investigations and user feedback.
- Incremental indexing.
- Stale index detection and invalidation.
- Improved repository ingestion safeguards.
- Package-level search filters.
- Revision-aware source citations.
- Multi-repository retrieval evaluation.
- Architecture-level question answering.
- User usability evaluation.
- Final project report and demonstration.

## Saved Investigations and Feedback

CodeMap supports persistent investigation notebooks,
allowing developers to save and revisit code exploration
sessions across multiple repositories.

### Investigation Features

- Save investigations with a unique identifier.
- Store repository information, search queries and search modes.
- Record selected symbols and source references.
- Add and edit investigation titles and notes.
- Browse investigation history.
- Filter investigations by repository.
- Delete investigations with confirmation.
- Export investigations and feedback as JSON.

### Feedback Features

- Optional numerical ratings from 1 to 5.
- Helpful or not helpful assessments.
- Written feedback comments.
- Average rating calculations.
- Helpfulness percentage calculations.
- Feedback history for individual investigations.
- Automatic feedback removal when an investigation is deleted.

### How to Use

1. Open the CodeMap Streamlit application.
2. Select an indexed repository.
3. Enter a search query and select a symbol.
4. Open the Saved Investigations tab.
5. Enter an investigation title and notes.
6. Save the investigation.
7. Select a saved investigation from the history.
8. Edit notes, submit feedback or export the investigation.

### JSON Export

Investigations can be exported using the Download
Investigation (JSON) button.

The exported JSON contains:

- Investigation metadata.
- Repository information.
- Search query and search mode.
- Selected symbol.
- Source references.
- Investigation notes and timestamps.
- Feedback records.
- Aggregated feedback statistics.

A Preview or Copy JSON option is available as an
alternative if browser downloads fail.

### Persistent Storage

Investigation and feedback records are stored locally
in a SQLite database:

    .codemap_workspace/investigations.db

Foreign key constraints maintain referential integrity.
Deleting an investigation also deletes its associated
feedback records.

### Phase 4 Testing

| Test category | Tests passed |
|---|---:|
| Previous automated tests | 69 |
| Investigation manager | 20 |
| Feedback manager | 25 |
| Total | 114 |

All 114 automated tests passed in 7.82 seconds
during the final backend regression test.

### Known Limitations

- Browser downloads may be affected by Google Colab
  proxy behavior. JSON preview and direct Colab export
  provide alternatives.
- Saved investigations capture selected search context
  rather than a complete snapshot of all search results.
- Source references may become outdated after repository
  modifications or re-indexing.
- Investigation history currently requires an active
  indexed repository in the application.
- Local database persistence does not guarantee survival
  after a Google Colab runtime reset.
- Automated backend tests do not establish complete
  browser compatibility or full code coverage.
