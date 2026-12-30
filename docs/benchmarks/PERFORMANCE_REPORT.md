# CodeMap Performance Evaluation

## Overview

Performance evaluation of full indexing, incremental indexing and search latency using Requests and Flask.

## Benchmark methodology

- Environment: Google Colab.
- Embeddings: BAAI/bge-small-en-v1.5.
- Full indexing: 3 runs per repository.
- Unchanged indexing: 10 runs per repository.
- Incremental indexing: 5 runs per scenario per repository.
- Search: 5 queries per repository, 3 modes, 5 repetitions.
- Search result limit: 10.
- Total measured operations: 206.
- Indexing comparisons use median durations.
- Search latency uses warm-up runs before measurement.

## Indexing performance

| Repository | Operation | Median seconds | Speedup | Reduction |
|---|---|---:|---:|---:|
| Requests | Full | 134.1231 | 1.00x | 0.0000% |
| Requests | Unchanged | 0.2422 | 553.77x | 99.8194% |
| Requests | Addition | 0.1725 | 777.53x | 99.8714% |
| Requests | Modification | 0.1632 | 821.83x | 99.8783% |
| Requests | Deletion | 0.1591 | 843.01x | 99.8814% |
| Flask | Full | 225.0979 | 1.00x | 0.0000% |
| Flask | Unchanged | 0.2280 | 987.27x | 99.8987% |
| Flask | Addition | 0.2160 | 1042.12x | 99.9040% |
| Flask | Modification | 0.2314 | 972.77x | 99.8972% |
| Flask | Deletion | 0.2262 | 995.13x | 99.8995% |

## Search latency

| Repository | Mode | Mean ms | Median ms | Maximum ms |
|---|---|---:|---:|---:|
| Flask | hybrid | 52.662 | 49.614 | 86.034 |
| Flask | lexical | 1.484 | 0.779 | 4.776 |
| Flask | semantic | 50.637 | 48.823 | 83.731 |
| Requests | hybrid | 37.968 | 35.128 | 64.552 |
| Requests | lexical | 0.880 | 0.717 | 2.116 |
| Requests | semantic | 33.719 | 33.564 | 40.880 |

## Database storage

| Repository | Mean database size (MiB) |
|---|---:|
| Flask | 6.2383 |
| Requests | 3.7578 |

## Performance charts

### 01 indexing duration

![01 indexing duration](charts/01_indexing_duration.png)

### 02 indexing speedup

![02 indexing speedup](charts/02_indexing_speedup.png)

### 03 unchanged indexing stability

![03 unchanged indexing stability](charts/03_unchanged_indexing_stability.png)

### 04 incremental variability

![04 incremental variability](charts/04_incremental_variability.png)

### 05 search latency

![05 search latency](charts/05_search_latency.png)

### 06 database storage

![06 database storage](charts/06_database_storage.png)

## Key findings

- All 56 measured indexing operations passed.
- All 150 measured searches completed successfully.
- Original databases were preserved.
- Unchanged refreshes generated no new embeddings.
- Single-file updates reused existing unchanged embeddings.
- Every measured search completed within 100 milliseconds.

## Limitations

- Only two repositories were evaluated.
- Incremental changes used synthetic single-function files.
- Model initialization may affect initial measurements.
- Full and incremental runs were conducted in separate batches.
- Incremental tests used isolated repository copies without Git metadata.
- Full rebuilds used the current engine, not the historical implementation.
- Colab resource variability may affect reproducibility.
- Search latency does not establish retrieval relevance or accuracy.
- The earlier failed compatibility run is excluded.
- Package versions were recorded at export time.
- Results do not establish performance on much larger repositories.

## Further evaluation

Retrieval accuracy, Recall@K, MRR, citation correctness and independently reviewed queries require separate evaluation.
