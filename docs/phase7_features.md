# CodeMap developer walkthrough

Apply this update to the feature branch at 88c742e. Restart Streamlit. Refresh each existing managed index once before use. Format 3 stores static imports and requires a one-time rebuild, including embeddings when enabled. The original CLI still uses full indexing. Back up the private workspace while the app is stopped. Do not commit the backup.

## Try a trace

Use the [demo fixture](demo.md). Search for submit_order, expand the exact result and choose **Trace this result**. Enable the two-step question. Check that the chain leads to checkout and order_total. Follow a caller or callee with the selector to inspect code and static file imports. Try adding an aliased import to the fixture and refresh. Import statements include local and conditional imports. They are syntactic references, without resolution of dynamic imports or proof that a module loaded.

The guided question explains delegation from a chosen result using up to five calls per definition for two steps. Manual traces show up to five definitions. Ambiguous targets require manual selection. Matching is heuristic. Arbitrary natural-language architectural reasoning, precise dispatch and import-to-definition links remain open.

## Search and saved evidence

Package choices represent indexed folders, including namespace-style layouts and non-package folders. A selected prefix includes descendants. The path and kind filters apply alongside it before ranking. Result previews show the first 12 lines of a definition. Search results persist across rating and trace actions.

A saved rating replaces the prior rating for that repository, indexed Python fingerprint, query, mode, path, qualified name and start line. Ratings are workspace-wide and stored separately from investigation feedback. Download JSON for the current query, mode and revision from the search panel. Ratings may contain sensitive queries and persist after repository removal. Use only a trusted, single-user workspace.

New investigations store the indexed Python fingerprint. Changed fingerprints flag possible staleness even for unrelated edits. Legacy records without fingerprints remain unverified. This check compares indexes. Run the separate freshness check to detect unindexed source edits.

## Ingestion policy

Configure the environment before launching the app or CLI. Positive integer limits apply to eligible Python files.

| Variable | Default | Scope |
|---|---:|---|
| CODEMAP_MAX_FILE_BYTES | 2097152 | Single Python file |
| CODEMAP_MAX_SOURCE_BYTES | 104857600 | Total eligible Python bytes |
| CODEMAP_MAX_FILES | 10000 | Eligible Python file count |
| CODEMAP_EXCLUDE | empty | Additional comma-separated case-insensitive globs against basename or relative path |

For example, set CODEMAP_EXCLUDE to private,config/local*.py to prune private directories and omit matching files. The scanner also skips symlinks, .codemap_workspace, secrets.py, credentials.py and local_settings.py. Oversize input aborts indexing. Refresh after policy changes and check success before searching. Failed refreshes retain the prior index, which could contain previously allowed content. A policy change does not erase historical exports or ratings.

These checks do not cap checkout size, protect against concurrent malicious path changes or recognize every secret. Avoid untrusted trees and restrict access to the server. Review outbound evidence independently before authorizing Gemini.

Run the new checks with `python -m pytest -q tests/test_phase7.py` and the complete suite with `python -m pytest -q`. Semantic tests in the new module use deterministic vectors. The original core tests require a cached model or download access.
