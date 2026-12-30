# CodeMap API costs, compute budget and licensing

Reviewed 30 December 2026 against the Phase 6 evidence at `88c742e`. Costs below are in US dollars. The figures separate measured use from a planning estimate.

## What requires a paid service?

The [local demo](demo.md) can run without a Gemini key. CodeMap uses Python AST parsing, SQLite FTS5 and local FastEmbed inference. Semantic and hybrid search require model weights, which may need downloading on first use. Lexical search works with embeddings disabled. Only optional AI explanations require Gemini. Replaying saved citations requires no new generation.

## Gemini cost estimate

The [original API summary](gemini/original_summary.json) records 15 successful explanations using `gemini-3.5-flash-lite`, zero successes requiring retries, 33,122 total tokens and 2.962 seconds mean latency. This covers that evaluation batch only. It excludes development experiments.

[Google's standard pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite) lists $0.30 per million text input tokens and $2.50 per million output tokens including thinking. The estimate assumes uncached standard paid text generation, no paid tools and no additional billable tokens beyond those recorded.

| Component | Recorded tokens | USD per million | Estimated USD |
|---|---:|---:|---:|
| Input | 23,764 | 0.30 | 0.0071292 |
| Output | 9,358 | 2.50 | 0.0233950 |
| **Total** | **33,122** | | **0.0305242** |

At the same average token mix, one explanation costs approximately $0.002035 and 100 cost $0.2035. The formula is `(input_tokens × input_rate + output_tokens × output_rate) / 1,000,000`. The invoice depends on account tier, quotas and applicable rates. No billing record was inspected. Free-tier eligibility, taxes, hosting and storage are outside the estimate.

**Suggested operating budget.** Use local explanations for rehearsals. For a live presentation allow one optional generation and switch to local mode on failure. For a repeat evaluation plan 15 responses and a $0.10 review threshold. Recheck rates and monitor actual usage, including retries. This is a proposed manual budget, with no automatic spending cap in CodeMap.

## Compute and storage

Plan for one CPU runtime with local disk and a cached `BAAI/bge-small-en-v1.5` model. No model training or dedicated GPU is required. The restored Colab indexing run recorded the following values.

| Repository | Python files | Embedded symbols | Full build, seconds | Index, MiB |
|---|---:|---:|---:|---:|
| Click | 145 | 2,118 | 388.99 | 8.50 |
| HTTPX | 60 | 1,241 | 236.68 | 5.10 |
| Jinja | 60 | 1,822 | 359.46 | 7.93 |
| **Total from unrounded measurements** | **265** | **5,181** | **985.13** | **21.54** |

The full rebuild took about 16 minutes 25 seconds. Reserve 25 minutes for a comparable rebuild after setup. Allow extra time for downloads. The index sizes exclude source checkouts, Python packages, model cache, temporary database copies and backups. Peak RAM, total disk growth and Colab charges were not measured. Keep a verified backup outside the temporary runtime.

The [retrieval study](retrieval/README.md) recorded mean query times of 3.77 ms lexical, 82.75 ms semantic and 84.73 ms hybrid over 216 measured searches. The separate [incremental benchmarks](benchmarks/PERFORMANCE_REPORT.md) used Requests and Flask. Their refresh timings should not be extrapolated to arbitrary repositories.

## Source and model license inventory

The links identify upstream projects. License labels come from project pages and the model card. The revision-specific notice check below remains open.

| Resource | Revision or identifier | Listed license | Use |
|---|---|---|---|
| [Requests](https://github.com/psf/requests) | c184a0aa | Apache-2.0 | Development and benchmarks |
| [Flask](https://github.com/pallets/flask) | 49943b5a | BSD-3-Clause | Benchmarks |
| [Click](https://github.com/pallets/click) | fb0a8e1a | BSD-3-Clause | Retrieval evaluation |
| [HTTPX](https://github.com/encode/httpx) | e347fb5e | BSD-3-Clause | Retrieval evaluation |
| [Jinja](https://github.com/pallets/jinja) | b09c8735 | BSD-3-Clause | Retrieval evaluation |
| [BGE small English](https://huggingface.co/BAAI/bge-small-en-v1.5) | BAAI/bge-small-en-v1.5 | MIT | Local embeddings |

## Release checklist

- Check LICENSE, NOTICE and any file-specific terms in each exact checkout before distributing source or excerpts. Preserve required notices. The model revision was not recorded in the retrieval run metadata.
- Review installed dependency versions and their licenses separately from the datasets. See [requirements.txt](../requirements.txt). The inventory above does not cover every transitive package.
- Keep repository clones, indexes containing source, credentials and private evidence out of the public release. Review exported investigation notes and AI prompts before sharing.
- Use Gemini only with permission to transmit selected evidence and follow the [Gemini API terms](https://ai.google.dev/gemini-api/terms). Credential screening can miss sensitive data. Use local mode for restricted material.
- The upstream licenses do not choose a license for CodeMap. Confirm ownership and course policies with the team before adding a root LICENSE file.
