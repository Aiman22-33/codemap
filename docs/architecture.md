# CodeMap architecture

Implementation reference — `88c742e` on `feature/ui-development`.

CodeMap helps developers locate Python definitions, trace probable calls and save investigations. The diagrams show logical operations and data access. Arrows indicate the direction of a request or processing step. Teal marks persisted data or returned results. Amber marks fallback paths or external processing.

## System overview

![System overview](architecture/01_system.png)

The Streamlit app coordinates repository management, search, navigation and investigation history. The CLI uses the original full indexer. Both interfaces call shared search and navigation functions with a SQLite connection. Each managed repository has its own index. The CLI can use a separate database path.

`repository_health_ui.py` calls `source_freshness.py` to compare current files with stored metadata. `visualization.py` renders inferred dependencies with Graphviz. Static matching can confuse methods with the same name on different classes.

## Repository refresh

![Repository refresh](architecture/02_index.png)

The manager uses `incremental_index_repo`. Compatibility depends on schema, index format, repository root, embedding settings and stored records. `file_metadata.py` hashes Python source and `change_detector.py` classifies added, modified, deleted and unchanged files.

A rename becomes a deletion and an addition. A deletion alone has no replacement source to parse. Unchanged symbols retain their embeddings. Syntax errors can abort the build before validation. Fix the source and refresh again. The fingerprint covers indexed Python content, so a change elsewhere may leave it unchanged.

## Search and ranking

![Search and ranking](architecture/03_search.png)

The search functions in `search.py` apply the file and type filters to each candidate pool. Lexical retrieval weights symbol names and qualified names more heavily than documentation and source. Semantic retrieval compares the query vector with stored symbol vectors.

Hybrid search requests up to three times the result limit from each method. It combines candidates by symbol ID, adding `weight / (60 + rank)` for each list containing a symbol. Ranks start at one. Both weights default to one. The user can enter a returned symbol in the navigation panel. The diagram does not imply automatic selection or direct links.

In the [held-out evaluation](retrieval/README.md), semantic search led on Hit@10 and hybrid led on Hit@1.

## Source-grounded explanations

![Source-grounded explanations](architecture/04_gemini.png)

The app obtains symbol evidence through `explain_symbol`. The AI path uses that selected evidence. It does not automatically send a top-ten search list. `llm_explanation.py` requires permission, screens evidence and the prompt, and calls Gemini only when configured. Screening detects configured patterns and can miss sensitive content. Use local mode for restricted repositories.

`citation_validator.py` checks exact references and ranges contained within allowed evidence. A valid location can accompany a mistaken claim. The [Gemini audit](gemini/README.md) and [workflow report](evaluation/README.md) distinguish citation parsing from factual accuracy.

## Investigations and feedback

![Investigations and feedback](architecture/05_history.png)

The UI uses `investigation_ui.py` and two managers backed by `investigation_db.py`. The shared file is `.codemap_workspace/investigations.db`. Unique IDs separate records with matching titles. Average ratings exclude unanswered ratings. Helpfulness uses only answered assessments.

JSON contains the investigation, feedback records and summary. Feedback applies to the saved investigation. A saved path and line range may become stale after source changes. The export does not preserve a complete historical source snapshot. Back up local files before resetting Colab.

## Updating the diagrams

Edit the corresponding DOT source in `docs/architecture/`. With the Graphviz system executable installed, run this from the repository root.

```bash
for file in docs/architecture/*.dot; do
  dot -Tpng -Gdpi=192 "$file" -o "${file%.dot}.png"
done
```
