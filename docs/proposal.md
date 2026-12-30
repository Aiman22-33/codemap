# CodeMap — Semantic Source-Code Navigator

**DSC 120A · Project 2 · Retrospective proposal · 30 December 2026**

This document reconstructs the product plan from the course brief and implementation through commit `88c742e`. The first recorded commit already includes working code. This document cannot establish that the proposal or acceptance criteria were recorded before development.

## Problem and intended users

A developer joining a Python project may know what the software does without knowing its vocabulary. Searching for “How are subcommands registered?” can miss a method named `Group.add_command`. A contributor also needs to know where a method is defined, who might call it and whether the indexed source is current.

CodeMap targets developers onboarding to a repository, maintainers assessing a change and students tracing control flow. Its main goal is to take a question to inspectable source evidence. A secondary goal is to preserve the investigation so someone can revisit the reasoning.

## Product scope

| User task | Implemented approach | Remaining scope |
|---|---|---|
| Manage repositories | Register local Python trees, display health, incrementally refresh and remove managed indexes | Enforce configurable sensitive-file exclusions and resource limits |
| Locate code | Rank symbols with lexical, semantic or hybrid search, filtering by file path and symbol type | Dedicated package filter and inline matching excerpts |
| Trace behavior | Inspect definitions, probable usages, callees, impact and dependency graphs | Import relationships, direct navigation links and multi-step architecture questions need further work or verification |
| Explain a symbol | Show local evidence and optional Gemini explanations with source ranges and uncertainty | Improve caller attribution and evaluate claim-level correctness |
| Revisit work | Save queries, symbols, notes and source references, record investigation feedback and export JSON | Per-match feedback and revision-specific historical snapshots |

## Architecture and data flow

![Streamlit and CLI components, index storage, investigations and optional Gemini](architecture/01_system.png)

The repository manager scans Python files, compares hashes and uses the Python AST to extract definitions and calls. SQLite stores file locations, full-text records, optional embedding vectors and revision metadata. A compatible unchanged index can be reused. The CLI retains the original full-indexing path.

Search identifies candidate symbols. Navigation and local explanations use indexed evidence. Only the optional AI path sends selected evidence to Gemini after permission and screening. The validator checks returned locations against allowed references. A separate SQLite database stores investigations and feedback.

See the [architecture guide](architecture.md) for all five diagrams and the [project README](../README.md) for installation and testing.

## Data access and licensing

The brief names CodeSearchNet. The reported experiments instead use public Python repositories so the team can test repository management, revisions and navigation against complete source trees. No CodeSearchNet result is claimed. Confirm that this substitution is acceptable for assessment.

| Upstream repository | Role | Commit prefix | Upstream license |
|---|---|---|---|
| [Requests](https://github.com/psf/requests) | Development and performance | c184a0aa | Apache-2.0 |
| [Flask](https://github.com/pallets/flask) | Performance | 49943b5a | BSD-3-Clause |
| [Click](https://github.com/pallets/click) | Held-out retrieval | fb0a8e1a | BSD-3-Clause |
| [HTTPX](https://github.com/encode/httpx) | Held-out retrieval | e347fb5e | BSD-3-Clause |
| [Jinja](https://github.com/pallets/jinja) | Held-out retrieval | b09c8735 | BSD-3-Clause |

Clone authorized repositories locally and verify revisions before indexing. License labels reflect upstream project pages. Check each pinned revision and any third-party files before redistribution. Retain applicable copyright, license and notice files. Keep private checkouts, databases, credentials and restricted source outside Git. Repository separation reduces leakage risk, though cross-repository duplicate code has not been ruled out.

## Non-functional requirements and risks

- **Safety.** Parse source without importing it for indexing. Treat source and documentation as untrusted input. Restrict demonstrations to approved repositories while Git handling, size limits and exclusions are being hardened.
- **Privacy.** Default to local explanations. Require explicit permission before external generation. Pattern screening can miss secrets. Keep keys outside source control and use local mode whenever sharing is prohibited.
- **Recovery.** Preserve the prior usable index after a failed refresh. Warn about stale references and verify freshness after recovery. Back up persistent data before a Colab runtime reset.
- **Resources.** Reuse cached CPU embeddings and measure indexing time, database size and query latency. Large-repository memory behavior still needs stress testing.
- **Cost.** Local retrieval requires no Gemini requests. The observed 15-response batch used 23,764 input and 9,358 output tokens. For rates per million tokens, estimate the batch fee as `0.023764 × input rate + 0.009358 × output rate` under simple input/output billing. Check applicable rates and quotas before a new batch. This estimate excludes compute, storage and extra retries. Replaying saved citations requires no new generation.

## Five acceptance journeys

These are retrospective acceptance scenarios for a repeatable demonstration. Record observed outcomes separately. The existing automated workflow sample covers only part of this matrix.

| Journey | Reproducible action | Measurable acceptance criterion |
|---|---|---|
| 1. Import | Register the pinned Click checkout in an empty workspace with embeddings enabled | 145 indexed files, 2,118 symbols, zero missing embeddings and current source status |
| 2. Explore | Select Click, run hybrid search for `Group.add_command` with ten results, then inspect the definition | A matching symbol appears in the top ten and inspection opens the definition in `src/click/core.py` |
| 3. Trace | Inspect `Session.request` in the pinned Requests checkout, then open callees and local explanation | The call at line 651 shows `Session.send` as a candidate with ambiguity visible and an inspectable source reference |
| 4. Recover | In a disposable repository index a valid function, introduce a syntax error, refresh, then repair and rename the function and refresh again | Failed refresh preserves the prior index. Recovery finds the new name, removes the stale symbol and restores current freshness |
| 5. Save and remove | Save an investigation for a disposable repository, add a rating of 5, reopen, export JSON and remove the repository | Export preserves the query, reference and one rating. The managed index disappears while the original source remains intact |

## Evaluation design and observed results

Use SQLite FTS5 with BM25 as the keyword baseline. Compare cosine similarity over FastEmbed vectors and hybrid reciprocal rank fusion on the same frozen questions. Keep failed queries in the denominator. Compute Hit@K from any labeled match, Recall@K from the fraction of labeled targets retrieved per query and MRR@10 from the first labeled rank, scoring misses as zero.

The [retrieval evaluation](retrieval/README.md) used 72 questions, 132 AI-assisted relevance references and 216 searches. Labels were frozen before retrieval without independent human review. They may omit valid alternatives.

| Mode | Hit@1 | Recall@10 | MRR@10 | Mean latency |
|---|---:|---:|---:|---:|
| Lexical | 19.44% | 39.75% | 0.2873 | 3.77 ms |
| Semantic | 37.50% | 66.20% | 0.5113 | 82.75 ms |
| Hybrid | 40.28% | 58.98% | 0.4871 | 84.73 ms |

Semantic search retrieved the largest fraction of labeled targets at ten. Hybrid placed a target first most often. Lexical search had the lowest mean latency.

The [workflow evaluation](evaluation/README.md) completed 12 of 15 automated workflows without fallback. C06, H11 and H21 missed the hybrid top ten. Known targets allowed downstream checks to continue. The 147 successful checks out of 150 include those assisted steps. Feedback was synthetic.

The [Gemini audit](gemini/README.md) examined 15 explanations for selected targets separately from retrieval. Reprocessing the same responses after correcting grouped-reference parsing changed the accepted count from 158 of 185 to 209 of 209. The counting unit changed. Location checks cannot establish factual accuracy or compare explanation quality across retrieval modes.

Use the [performance report](benchmarks/PERFORMANCE_REPORT.md) for indexing and storage measurements. Further evaluation should cover large files, misleading queries, independent labels and, where practical, three external usability participants. Record difficulties, reproduce defects and document a change or justified decision. No independent usability study has been conducted.

## Milestones and responsibilities

| Recorded milestone | Evidence |
|---|---|
| Baseline indexing, search and navigation | `beaa7a8` |
| Streamlit and repository management | `5539ac9`, `72021c4` |
| Navigation, explanations and validation | `b24289c` |
| Investigation history and feedback | `e7f67cd` |
| Incremental refresh and performance | `a6cc29f` |
| Held-out evaluation and citation replay | `88c742e` |

The following is a proposed division for final review. Actual individual ownership requires team confirmation and supporting commit or issue links.

| Review role | Responsibility |
|---|---|
| Baseline and retrieval reviewer | Reproduce indexing and search, verify scoring and explain ranking trade-offs |
| Application and integration reviewer | Demonstrate repository management, recovery, navigation, persistence and export |
| Evaluation and documentation reviewer | Check labels, failure cases, citation evidence, cost assumptions and release instructions |

All three members should be able to explain the complete system. Before submission, record actual assignments, maintain the [dated progress log](../PROGRESS.md), verify milestone tags and include reproducible release instructions. Preserve the original commit chronology.
