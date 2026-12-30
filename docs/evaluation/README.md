# CodeMap evaluation | Phase 6

**Semantic search provided the widest top-10 coverage. Hybrid ranked exact identifiers best.** In a separate integration exercise, 12 of 15 workflows completed with a labeled search result. All three incomplete workflows missed at retrieval. The available evidence supports using semantic search for descriptive queries and investigating hybrid ranking for identifier lookups.

## 1. Retrieval across three Python repositories

The benchmark used 72 frozen questions, 24 each for Click, HTTPX and Jinja. The three indexes held 5,181 symbols across 265 files. Each query ran once per mode after warm-up, for 216 measured searches. The 132 AI-assisted relevance labels were frozen before retrieval. They may omit useful alternatives and received no independent human review.

|Mode|Hit@1|Hit@5|Hit@10|Recall@10|MRR@10|Mean ms|
|---|---:|---:|---:|---:|---:|---:|
|Lexical BM25|19.44%|37.50%|50.00%|39.75%|0.2873|3.77|
|Semantic BGE|37.50%|70.83%|77.78%|66.20%|0.5113|82.75|
|Equal-weight hybrid RRF|40.28%|59.72%|72.22%|58.98%|0.4871|84.73|

Hit@K measures whether any labeled symbol appeared. Recall@K measures the mean fraction of labeled symbols retrieved per question. MRR@10 averages the reciprocal rank of the first match, assigning zero to misses. Matching used repository, path, qualified name and starting line.

Hybrid placed a labeled result first for 11 of 12 exact identifiers, compared with 4 for semantic. For the other 60 questions semantic led 23 to 18. The two-question overall hybrid lead therefore depends on the query mix. Eleven questions had no labeled top-10 match in any mode. No routing strategy was tested. Use a separate development set to tune one.

[Retrieval analysis and rankings](../retrieval/README.md) · [Earlier indexing and latency benchmark](../benchmarks/PERFORMANCE_REPORT.md)

## 2. Workflow completion

Each repository contributed one query from each of five categories. The runner selected the first labeled match in the hybrid top ten. This simulates a developer who can recognize the right result. Seven questions had a match at rank one and five more at ranks two through five. No additional matches appeared at ranks six through ten. Ranks agreed with the original hybrid run on all 15 questions.

![First relevant rank by repository](workflows.png)

|Repository|Complete workflows|Checks passed|Fallback IDs|
|---|---:|---:|---|
|Click|4/5|49/50|C06|
|HTTPX|3/5|48/50|H11, H21|
|Jinja|5/5|50/50|None|
|Total|12/15 (80%)|147/150 (98%)|3|

All searches returned results. The missed targets concerned subcommand resolution, merging headers and mapping transport exceptions. On each miss the runner supplied a known target to exercise the remaining eight stages. The fallback allowed the checks to continue but the workflow still counted as unsuccessful. All 120 downstream checks passed, including 24 after fallback. No checks were skipped.

The eight stages covered symbol inspection, callers, callees, impact traversal, local explanation, source matching, investigation persistence and feedback with JSON serialization. Navigation checks verified data shape and symbol identity where applicable. Empty caller lists were allowed. Synthetic feedback exercised storage. JSON round trips ran in Python. The workflow did not exercise browser downloads, human selection, Gemini generation or independent usability. The 98% figure describes checks with shared dependencies and must not be interpreted as user success.

[Workflow records](workflows.csv) · [Stage counts](summary.json) · [Runner](../../eval/run_end_to_end.py)

## 3. Gemini explanations and citation parsing

The separate generation exercise supplied 15 known symbols directly to gemini-3.5-flash-lite. All responses contained the five requested sections. Generation averaged 2.962 seconds and consumed 33,122 tokens. These results do not measure generation from the symbol a user would choose in the workflow.

![Original and updated parser counts](citations.png)

|Saved-response replay|Original|Updated|
|---|---:|---:|
|Exact matches|95|145|
|Supported ranges|63|64|
|Unsupported entries|27|0|
|Accepted entries|158/185 (85.41%)|209/209 (100%)|
|Responses with all checks passing|5/15|15/15|

All 27 flagged entries grouped multiple full references inside one pair of brackets. The revised parser splits components and deduplicates per response. This changes the denominator. The same saved text was replayed without additional API calls. The patch improved parsing on this sample. It did not correct factual mistakes such as mixing synchronous and asynchronous HTTPX callers. Reference checks cannot establish whether the cited lines support every claim.

[Source review](../gemini/README.md) · [Per-response comparison](../gemini/validator_comparison.csv)

## 4. Verification and limitations

The Colab regression run reported 285 tests passed plus seven subtests in 28.09 seconds. The performance study on Requests and Flask used 206 operations under separate conditions. Its timing numbers should be interpreted within that study. The small selected workflow sample overlaps with the retrieval questions. It is not independent replication. Priorities for further study include independent relevance annotation, direct user observation and class-aware caller resolution.

From the project root, run `python docs/evaluation/verify.py` with Matplotlib installed to check saved aggregates, compare ranks and regenerate the two charts. Run `python -m pytest -q` for regression tests. The data checks require the existing docs/retrieval and docs/gemini folders. Fresh workflow runs require the pinned source trees, frozen questions and SQLite indexes in the Colab paths used by the runner. No credentials or databases are included in this documentation update.
