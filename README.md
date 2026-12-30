# CodeMap — Semantic Source-Code Navigator

Search a Python repository in plain English, inspect a definition and follow its probable callers and callees. CodeMap runs locally with Streamlit or a CLI. Gemini explanations are optional.

[Demo](docs/demo.md) · [Architecture](docs/architecture.md) · [Evaluation](docs/evaluation/README.md) · [Changes](CHANGELOG.md)

## Run locally

Use a trusted checkout, Python with SQLite FTS5 and a dedicated environment. The latest recorded Colab run used Python 3.13.18. From the project root on Linux or macOS run

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Open the address printed by Streamlit. The repository path must be accessible to the machine running the app. In Colab this means a runtime path, such as `/content/codemap_demo` after creating the sample.

1. Open **Add Repository**, choose a name and enter a local Python project folder. Use the [practice repository](docs/demo.md#create-an-isolated-practice-repository) for a disposable example.
2. Enable embeddings for semantic and hybrid search. The first run downloads the FastEmbed model. Leave embeddings off for lexical-only use.
3. Search for “Where is the total price of an order calculated?” Compare modes, narrow the folder or symbol type, and inspect the source preview.
4. Choose **Trace this result** to follow a possible call or inspect imports. Rate a match directly, or enter a symbol under **Code Navigation** to explain it and save an investigation.
5. Refresh after source edits. Check repository health before relying on old references. Remove only the disposable index when finished.

**Upgrading from Phase 6.** Back up the private workspace while the app is stopped. Refresh each existing managed index once to rebuild it in format 3, including embeddings when enabled. Older investigations without a fingerprint remain unverified.

## How it works

![CodeMap system overview](docs/architecture/01_system.png)

- **Indexing.** The AST parser extracts definitions, paths, line ranges, docstrings, calls and static import statements. SQLite stores full-text records and optional vectors. The repository manager hashes Python content, reuses unchanged files and stages updates before replacing the index.
- **Ranking.** Lexical search uses FTS5 and BM25. Semantic search compares local BGE vectors by cosine similarity. Hybrid search combines ranks by reciprocal rank fusion. Folder, file and type filters apply before ranking.
- **Exploration.** The guided two-step trace follows probable calls and stops automatic expansion at ambiguous targets. Manual tracing supports up to five definitions. Static imports include conditional statements. Runtime dispatch and dynamic imports may differ.
- **History.** Search ratings are scoped to a query, mode, indexed revision and symbol location. Investigation feedback is separate. Export both through their respective JSON controls. A fingerprint change warns about any indexed Python change, even outside the cited file.

See the [Phase 7 walkthrough](docs/phase7_features.md) for limits, configuration and a cross-check of the trace behavior.

## CLI example

The CLI builds a full index. Replace the sample path with your checkout. These commands use no embedding model.

```bash
python -m codemap index /path/to/project --db .codemap.db --no-embed
python -m codemap search "checkout" --mode lexical --db .codemap.db
python -m codemap show checkout --full --db .codemap.db
python -m codemap usages checkout --db .codemap.db
python -m codemap impact checkout --depth 2 --db .codemap.db
```

## Privacy and resource limits

Use only authorized repositories in a trusted, single-user environment. Keep `.codemap_workspace/`, database files, secrets and private exports out of Git. Local files in Colab can disappear after a reset. Removing a repository can leave saved investigations and ratings behind.

Set `CODEMAP_EXCLUDE` to comma-separated path or filename patterns before startup. Defaults limit eligible Python content to 2 MiB per file, 100 MiB total and 10,000 files. Limits do not cap checkout size. Reindex after changing policy. A failed refresh can leave the prior content searchable.

Local explanations need no API key. For optional Gemini use, configure `GEMINI_API_KEY` privately in the app process and authorize transmission only for shareable evidence. Screening is heuristic. Check generated claims against their sources. See [costs, compute and licenses](docs/costs_and_licenses.md).

## Verification

```bash
python -m pytest -q tests/test_phase7.py
python -m pytest -q
python docs/evaluation/verify.py
```

Phase 7 added 13 tests. The Colab regression run passed **298 tests and 7 subtests in 39.00 seconds**. The full suite needs a cached model or download access. The final command verifies the saved Phase 6 evaluation summaries.

## Recorded evaluation

The [retrieval study](docs/retrieval/README.md) at `88c742e` compared 216 searches across 72 held-out questions on Click, HTTPX and Jinja. The 132 relevance references were AI-assisted and lacked independent human review.

| Mode | Hit@1 | Recall@10 | MRR@10 | Mean latency |
|---|---:|---:|---:|---:|
| Lexical | 19.44% | 39.75% | 0.2873 | 3.77 ms |
| Semantic | 37.50% | 66.20% | 0.5113 | 82.75 ms |
| Hybrid | 40.28% | 58.98% | 0.4871 | 84.73 ms |

Hybrid led on first-place hits. Semantic search found the largest share of labeled targets in the first ten. The Phase 7 demo used a separate small repository and did not repeat this benchmark.

- [Workflow evaluation](docs/evaluation/README.md) — 12 of 15 automated workflows completed without fallback. Three needed known targets after retrieval misses. The 147 of 150 successful checks include assisted steps and synthetic feedback.
- [Gemini audit](docs/gemini/README.md) — replaying 15 responses after a grouped-reference parsing fix changed location checks from 158/185 to 209/209. The counting unit changed. Caller attribution can still be wrong.
- [Indexing benchmarks](docs/benchmarks/PERFORMANCE_REPORT.md) — measurements on Requests and Flask used small synthetic changes. Performance depends on hardware and workload.

## Project records and next steps

The [retrospective proposal](docs/proposal.md), [progress log](PROGRESS.md), [contribution record](docs/contributions.md) and [backlog](docs/backlog.md) document scope and evidence. The proposal and initial backlog describe the Phase 6 baseline. Follow-up priorities include independent relevance and usability review, stronger repository isolation, import resolution and claim-level evaluation. The [earlier README](https://github.com/Aiman22-33/codemap/blob/88c742e/README.md) preserves the original Requests study and detailed phase notes.
