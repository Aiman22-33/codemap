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

Expected: `6 passed` (tests cover symbol extraction, call edges, FTS query building, lexical search ranking, usages, and impact).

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
- No MCP / editor integration yet; CLI is the current interface.
EOFcat > README.md <<'EOF'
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

Expected: `6 passed` (tests cover symbol extraction, call edges, FTS query building, lexical search ranking, usages, and impact).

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
- No MCP / editor integration yet; CLI is the current interface.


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
