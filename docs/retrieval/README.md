# CodeMap | Held-out retrieval evaluation

## Decision

Use semantic search as the starting point for descriptive questions. In this sample it returned a labeled symbol first on 23 of 60 descriptive questions, versus 18 for hybrid and 5 for lexical. For the 12 exact-identifier questions, hybrid ranked the target first 11 times, lexical 9 times and semantic 4 times. A query-based routing rule is a hypothesis for a new evaluation. It was not tested here.

## Design

The frozen benchmark contains 72 questions with 132 question–symbol references across Click, HTTPX and Jinja. Each repository contributes 24 questions. All indexed symbols, including tests, were eligible. Nine warm-up searches preceded or accompanied the three repository batches and were excluded from the 216 measurements. The runner shuffled questions within each repository using seed 631 and rotated mode order. Each query–mode pair was measured once.

Lexical retrieval used SQLite FTS5 BM25. Semantic ranking used cosine similarity with BAAI/bge-small-en-v1.5. Hybrid combined the top 30 candidates per mode with equal-weight reciprocal rank fusion, using a constant of 60. The top 10 results were evaluated. Identity required a matching repository, path, qualified name and starting line. This distinguishes overloads. Hit@K records whether any labeled symbol appeared. Recall@K divides distinct retrieved labels by all labels for that question. MRR@10 averages reciprocal first-hit ranks with zero for a miss. Each question counts equally.

## Results

|Mode|Hit@1|Hit@5|Hit@10|Recall@1|Recall@5|Recall@10|MRR@10|Mean ms|Median ms|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Lexical|19.44%|37.50%|50.00%|15.62%|32.18%|39.75%|0.2873|3.77|2.79|
|Semantic|37.50%|70.83%|77.78%|27.01%|57.82%|66.20%|0.5113|82.75|77.36|
|Hybrid|40.28%|59.72%|72.22%|28.63%|49.05%|58.98%|0.4871|84.73|75.37|

![Hit rates](charts/01_hit.png)
![Recall](charts/02_recall.png)
![Reciprocal rank](charts/03_mrr.png)

Semantic retrieved a labeled result in the first five for 51 questions, compared with 43 for hybrid and 27 for lexical. Its top-10 advantage over hybrid was four questions. Nine questions had a semantic hit and a hybrid miss, while five showed the reverse. All three methods succeeded on 33 questions.

![Latency](charts/04_latency.png)
![Trade-off](charts/08_tradeoff.png)

Lexical averaged 3.77 ms. Semantic and hybrid means were both below 85 ms, but their median ordering reversed. Single-run timing does not establish a stable speed difference between these two modes.

## Repository and category differences

![Repositories](charts/05_repositories.png)

Hybrid led Click by one top-10 hit (17 versus 16). Semantic led HTTPX by four (20 versus 16) and Jinja by one (20 versus 19). HTTPX contributed the entire net four-question advantage because the Click and Jinja differences canceled.

![Categories](charts/06_categories.png)

All methods reached 100% Hit@10 for exact identifiers. On implementation questions semantic ranked a labeled result first on 9 of 15, versus 3 for hybrid and 0 for lexical. On architecture questions hybrid found at least one labeled symbol on 12 of 15, yet its mean recall was only 39.78%. Semantic found at least one on 11 of 15 and averaged 44.44% recall. Finding an entry point can still leave much of a workflow uncovered.

## Failure analysis

![Misses](charts/07_misses.png)

There were 36 lexical, 16 semantic and 20 hybrid misses. These 72 mode-specific misses overlap. Eleven distinct questions had no labeled top-10 result in any mode.

|ID|Question focus|Observed first result and interpretation|
|---|---|---|
|C06|Resolve subcommands|Semantic returned test_repr.subcommand, a test example.|
|C09|Validate paths|Hybrid returned test_editor_windows_path_normalization, a narrower behavior.|
|C21|Unknown subcommands|Hybrid returned test_unknown_command, which may illustrate expected behavior.|
|C22|Reject or clamp numbers|Semantic and hybrid returned FloatRange. The label targets the shared conversion method.|
|H11|Merge headers|Semantic returned Request._prepare instead of BaseClient._merge_headers.|
|H14|Multipart assembly|Semantic returned FileField, a class containing a labeled method.|
|H16|Redirect handling|Hybrid returned test_follow_redirects, an example of behavior.|
|H19|Stream decoding|Semantic returned Response.iter_raw, an earlier stage of the workflow.|
|J09|Resolve variables|Semantic returned Context, the enclosing class.|
|J20|Missing templates|Hybrid returned BaseLoader.get_source, a more general loader interface.|
|J22|Parent path components|Hybrid returned Environment.get_template, a higher-level entry point.|

Some unlabeled hits could help a developer. The examples describe rank one and do not establish why a method missed. Test source-aware ranking, class-to-method navigation and query routing on development repositories before using fresh held-out questions. Preserve this run unchanged.

## Evidence and limits

AI-assisted judgments were frozen before retrieval without independent human review. They cover selected implementation symbols and may omit alternatives. Results describe agreement with those labels. They do not measure explanation correctness, user satisfaction or general performance across arbitrary projects. Category comparisons are exploratory, with 12–15 questions each. The two-question overall Hit@1 difference is descriptive. No significance claim is made.

The archived dataset matches the SHA-256 in run.json. All ranking targets matched that dataset. Recalculation from rankings reproduced the per-query scores and all three summary tables. Latency summaries use the recorded timings.

## Reproduction

Run python docs/retrieval/analyze.py with pandas, NumPy and Matplotlib to verify the recorded metrics and regenerate all figures. The raw rankings, per-query scores, misses and original runner are included. shared_misses.csv contains three rows per shared miss. The analysis script rewrites the charts and shared-miss table.

For a fresh benchmark, use CodeMap a6cc29f5611ce59bb08e9d4f832a48f8efe92b71 in Colab. Restore the frozen JSON under /content/evaluation_dataset/ and the three corresponding SQLite indexes under /content/evaluation_databases/ from the separate Drive backup. Run python docs/retrieval/run_heldout.py from the project root. Compare the hashes in run.json. The indexes are excluded from this package.

- Click fb0a8e1a6283e5267478120a6cc0a01909fff3b0
- HTTPX e347fb5e93b91f7cf63a575f595f33db8d90fe20
- Jinja b09c8735acaa4c2672efd24a254c417c161c0ded
