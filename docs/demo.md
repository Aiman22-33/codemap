# CodeMap demonstration and viva guide

**Target duration — 7 minutes** · Feature baseline `88c742e` · No Gemini key required

Show how a developer finds an order calculation, traces its callers, saves the evidence and recovers after a broken edit. The five scenarios below are a rehearsal script. Record actual outcomes separately from the [automated evaluation](evaluation/README.md).

## Prepare before presenting

From a local terminal in the CodeMap checkout, install the dependencies in a dedicated Python environment and launch the app.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address printed by Streamlit. In Colab, use your existing Streamlit launch and preview setup instead. The app and practice files must be on the same machine. Run the Python blocks in the same notebook kernel or a separate interactive Python session on that machine. Keep the session open.

### Create an isolated practice repository

```python
from pathlib import Path
from tempfile import mkdtemp

root = Path(mkdtemp(prefix="codemap_demo_")).resolve()
source = root / "orders.py"
original = '''def order_total(prices):
    """Calculate the total price of an order."""
    return sum(prices)

def checkout(prices):
    """Prepare an order for payment."""
    return order_total(prices)

def submit_order(prices):
    return checkout(prices)
'''
source.write_text(original, encoding="utf-8")
print("Repository name", root.name)
print("Repository path", root)
```

Use only the printed temporary directory for edits and removal. Rehearse once with embeddings enabled to cache the model. If the model is unavailable, use lexical search with embeddings disabled and show the [recorded comparison](retrieval/README.md) separately.

## Live demonstration

### 1 · Import and check health · 0:00–0:50

Open **Add Repository**. Enter the printed name and absolute folder path. Enable embeddings if available, add the repository and select it. Show **Repository Health**.

**Expected:** one Python file, three functions and current source freshness. Refresh without editing. Expect zero reindexed files. If the count differs, check the selected folder before continuing.

### 2 · Find the calculation · 0:50–2:00

Ask “Where is the total price of an order calculated?” Run **Search** using hybrid mode, then compare lexical and semantic results if enabled. Record the rank of `order_total` in each list. Clear filters first. If a method misses, record the miss and try the exact identifier in lexical mode.

**Expected:** locate `order_total` in `orders.py` and confirm lines 1–3 under **Inspect Symbol**. A successful identifier lookup does not erase a natural-language miss.

### 3 · Follow the call chain · 2:00–3:20

Enter `order_total` in **Code Navigation**. Use **Find Usages** and **Impact Analysis** at depth two. Change the symbol to `checkout`, open **Find Callees**, then **Explain Symbol** and generate a local explanation. Expand the supporting code.

**Expected:** `checkout` calls `order_total` on line 7. The second caller level contains `submit_order` on line 10. The local explanation for `checkout` points to lines 5–7. Explain that static matching can confuse methods with the same name.

**Optional AI demonstration:** use only the synthetic file, with permission and an API key configured privately. Review the outgoing evidence before opting in. Compare one generated claim with the source. If the API fails, show the local explanation. No live call is needed to discuss the [citation audit](gemini/README.md).

### 4 · Save and revisit evidence · 3:20–4:30

Keep `checkout` selected. In **Saved Investigations**, use the title “Order calculation trace” and note “checkout delegates to order_total on line 7.” Save once. Select the new record by its short ID, edit its notes and add one synthetic rating of 5 marked helpful. Reopen the record and preview or download JSON.

**Expected:** the same ID retains the query, symbol, notes and source reference. The export contains one feedback record and an average of 5. This demonstrates storage only. It is not a user satisfaction result.

### 5 · Recover, refresh and remove · 4:30–6:30

Introduce a syntax error in the disposable file.

```python
assert source.read_text(encoding="utf-8") == original
source.write_text("def broken(\\n", encoding="utf-8")
```

Refresh the demo repository. Expect an indexing failure. Confirm that the previous indexed definition is still available and check freshness. Never present the retained version as current. Repair the file and rename the function at both its definition and call site.

```python
repaired = original.replace("order_total", "basket_total")
source.write_text(repaired, encoding="utf-8")
```

Refresh again. Expect one modified file, one reindexed file and current freshness. Use **Inspect Symbol** to confirm `basket_total` exists and `order_total` no longer resolves. Reopen the saved investigation before removal. A valid line number alone cannot prove historical content is unchanged.

Confirm the active repository matches the temporary name. Export any wanted demo records first. Remove only that repository through the sidebar. Verify it leaves the registry and run the following check.

```python
assert source.is_file() and source.read_text(encoding="utf-8") == repaired
print("Original source folder retained", root)
```

For a separate managed-index deletion check, run the repository integration tests from the project root.

```bash
python -m pytest -q tests/test_incremental_repository_manager.py
```

### Close · 6:30–7:00

“Across 72 questions on Click, HTTPX and Jinja, hybrid search ranked a labeled target first most often. Semantic search found the largest share of labeled targets in the top ten. In 15 automated workflows, three needed a known target to continue. Those misses show where retrieval still needs improvement.”

## Rehearsal record

Record date, presenter, commit, environment and evidence location. Keep a failure visible even if a fallback later succeeds.

| Journey | Actual result | Pass / fail / skipped | Evidence or recovery |
|---|---|---|---|
| Import and unchanged refresh | | | |
| Search and rank by mode | | | |
| Calls and explanation | | | |
| Save, edit and export | | | |
| Failed refresh, repair and removal | | | |

## Viva questions

**Why use an AST?** It captures definitions, locations and call expressions without executing the imported Python files. Runtime dispatch and monkey-patching can still change actual behavior.

**How does hybrid ranking work?** Weighted reciprocal rank fusion combines rank positions by symbol ID. With default weights each list contributes `1 / (60 + rank)`. This avoids directly comparing BM25 and cosine scores.

**Which search mode should a developer choose?** In this benchmark lexical search averaged 3.77 ms. Hybrid led Hit@1 at 40.28%. Semantic led Recall@10 at 66.20% and MRR@10 at 0.5113. Results depend on the workload.

**Why are Hit@10 and Recall@10 different?** With three labeled targets and one in the top ten, Hit@10 is 1 and Recall@10 is one third. Only the first relevant rank contributes to reciprocal rank.

**Why report 80% and 98% together?** Twelve of 15 workflows passed every stage. Of 150 individual checks, 147 passed. Three retrieval misses used a known target for subsequent checks. These were backend exercises with synthetic feedback.

**Did Gemini become more accurate?** The same 15 saved outputs were rechecked after a parser correction. Accepted references changed from 158 of 185 to 209 of 209 because grouped references were counted differently. This measures location validity. Factual accuracy remains unestablished.

**What are the remaining limits?** AI-assisted labels lack independent review. The sample covers three held-out repositories. Browser usability and independent user satisfaction were not measured in the automated workflows. See the [backlog](backlog.md).
