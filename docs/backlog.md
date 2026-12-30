# CodeMap feature backlog

**Review date — 30 December 2026** · Baseline `88c742e` · Branch `feature/ui-development`

This retrospective review maps the [proposal](proposal.md) to delivery evidence and gaps. CM identifiers are local tracking IDs. Priority reflects the proposed order of work for submission. Open items describe future acceptance criteria. Verify means implementation or evidence still needs checking.

## P0 — Release and evidence gaps

| ID | Status | Outcome | Acceptance criteria |
|---|---|---|---|
| CM-01 | Open | Protect imported code | Configure excluded paths and maximum file and repository sizes. Test a synthetic secret file, an oversized file and an out-of-root symlink. Excluded content must stay out of symbols, full-text records, embeddings and AI prompts. A rejected refresh must preserve the prior index. |
| CM-02 | Verify | Demonstrate five integrated journeys | Run all five [proposal scenarios](proposal.md#five-acceptance-journeys) in the app. Log input, expected and observed behavior, revision and pass/fail for each. Include recovery after invalid syntax and prove removal leaves original sources intact. |
| CM-03 | Open | Establish independent relevance evidence | Have an independent reviewer map questions to source targets without seeing rankings. Preserve original labels, disagreements and decisions. Report any revised scores separately. Until then retain the AI-assisted label disclosure. |
| CM-04 | Open | Compare explanation quality across search modes | For the same fixed query sample, record the selected result from each mode and any misses. Use the same model and validation rules. Report valid locations and claim-level support separately. Include unsupported examples and token costs. |
| CM-05 | Open | Document project history and individual ownership | Link dated issues or pull requests and actual commits to tasks. Identify each contributor’s technical work and evidence. Record the late proposal date and any missing weekly history. Preserve original timestamps. |
| CM-06 | Verify | Publish reproducible milestones | Check remote tags first. For v0.1, v0.2 and v1.0, identify a tested commit, changelog, setup steps and expected demo or test output. Verify each tag remotely. Disclose any retrospectively created milestones. |
| CM-07 | Open | Confirm evaluation scope and permissions | Record the rationale for using repository snapshots instead of CodeSearchNet and any course decision on that substitution. Verify licenses at the pinned commits and document redistribution restrictions before sharing data. |

## P1 — Product requirements

| ID | Status | Outcome | Acceptance criteria |
|---|---|---|---|
| CM-08 | Open | Filter by package and inspect results | Add a package selector alongside path and symbol type. Test two packages containing identically named functions. All three search modes must respect combined filters and show matching snippets with exact line ranges. |
| CM-09 | Verify | Navigate calls and imports | Use a fixture with an aliased import and two same-named methods. Show the import relation and let the user follow caller and callee links to the correct file and lines. Mark unresolved alternatives explicitly. |
| CM-10 | Open | Answer multi-step architecture questions | Trace a request from entry point to dispatch across at least two symbols. Provide inspectable source ranges for each step, mark uncertain edges and explain missing evidence when no path can be established. |
| CM-11 | Open | Collect feedback on individual matches | Rate two search results independently. Reopen the investigation and verify each rating retains query, mode, repository revision and symbol identity. Export both without changing the investigation-level rating. |
| CM-12 | Open | Keep saved references meaningful after refresh | Save a reference and its source fingerprint. Change the file without changing line count, refresh and reopen. Flag the old reference as stale. Mark legacy records without fingerprints as unverified. |
| CM-13 | Verify | Test misleading queries and indexing limits | Add fixtures for a renamed function, missing symbol, misleading natural-language query and file just above the size limit. Verify stale names disappear, missing targets are handled, retrieval misses are counted and skipped files are reported. |
| CM-14 | Open | Review usability where practical | Observe at least three people outside the team attempting the same tasks. Record difficulties anonymously, reproduce critical defects and document a change or justified decision. If unavailable, state that no independent study took place. |

## P2 — Follow-up improvements

| ID | Status | Outcome | Acceptance criteria |
|---|---|---|---|
| CM-15 | Open | Improve retrieval on missed queries | Use a separate development set for tuning. Compare against frozen baseline settings on fresh unseen cases. Report Hit@1, Recall@10, MRR@10 and latency, including regressions. |
| CM-16 | Open | Make performance tests repeatable | Provide a single runner that records environment, warm-up, commit IDs, index size, memory and elapsed time. Confirm original database hashes remain unchanged. |
| CM-17 | Open | Align CLI and Streamlit refresh | Run the same fixture in both interfaces. Verify matching symbol counts, zero regenerated embeddings for unchanged files and recovery after a failed refresh. |

## Delivered capabilities and supporting evidence

| ID | Delivered behavior | Evidence |
|---|---|---|
| CM-18 | Baseline search and navigation expose definitions and probable callers. | [Core implementation](https://github.com/Aiman22-33/codemap/commit/beaa7a8) |
| CM-19 | Streamlit provides a repository workspace with registration, refresh, removal and search filters. | [Interface](https://github.com/Aiman22-33/codemap/commit/5539ac9) and [repository management](https://github.com/Aiman22-33/codemap/commit/72021c4) |
| CM-20 | Local explanations remain available when external generation fails. Gemini requires permission and screening. | [Explanation implementation](https://github.com/Aiman22-33/codemap/commit/b24289c) and [Gemini audit](gemini/README.md) |
| CM-21 | Investigations retain notes, references and feedback. JSON exports include the record and summary. | [Persistence and export](https://github.com/Aiman22-33/codemap/commit/e7f67cd) |
| CM-22 | Refresh reuses unchanged files, removes stale records and tracks source freshness. | [Incremental indexing](https://github.com/Aiman22-33/codemap/commit/a6cc29f) and [benchmarks](benchmarks/PERFORMANCE_REPORT.md) |
| CM-23 | Three modes were evaluated on 72 questions. Twelve of 15 automated workflows succeeded without fallback. C06, H11 and H21 missed the hybrid top ten. | [Evaluation commit](https://github.com/Aiman22-33/codemap/commit/88c742e), [retrieval](retrieval/README.md) and [workflows](evaluation/README.md) |

## Maintenance

For each change, record the date, CM ID, responsible contributor, issue or PR URL, acceptance result and evidence in the [progress log](../PROGRESS.md). Close a task only after checking its criteria. The commit links above identify implementation milestones. Dated issue and PR links and individual assignments remain unverified.
