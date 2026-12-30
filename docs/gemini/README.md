# CodeMap | Gemini explanation evaluation

## Findings

Gemini 3.5 Flash Lite produced 15 responses in 15 application-level attempts. All 15 passed the configured screening and had five nonempty requested sections. Generation averaged 2.962 seconds. The run used 23,764 input and 9,358 output tokens (33,122 total). A heading count measures formatting only.

The original validator accepted 158 of 185 entries (85.41%). Of these, 95 were exact matches and 63 were ranges inside the selected symbol. Five of 15 responses passed the full citation check. The original measurements remain in original_summary.json and original_metrics.csv.

|Repository|Original passes|Accepted entries|Original validity|Mean seconds|Tokens|
|---|---:|---:|---:|---:|---:|
|Click|3/5|55/61|90.16%|3.059|12,520|
|HTTPX|1/5|56/67|83.58%|2.614|10,182|
|Jinja|1/5|47/57|82.46%|3.212|10,420|

![Flags](charts/flagged.png)

## Why all 27 flags occurred

The extractor splits at the last colon before processing comma-separated line numbers. It treats two fully qualified references such as [httpx/_client.py:429, httpx/_models.py:139-379] as one malformed location. All 27 flagged groups had this structure. The audit separated 60 component references. All were in bounds in the supplied source archive and passed the original allowlist or selected-symbol range rule. After removing repeated locations separately within each explanation, 209 of 209 locations passed. This retrospective diagnostic changes the counting unit. Preserve 85.41% as the original run result. The audit covers entries recognized by the original extractor only. It cannot detect uncited assertions or prove that cited lines imply a claim.

See citation_groups.csv for every flagged group and component status in order. The selected source range used for each response was cross-checked against the frozen question's first target. The audit script assumes that the first bracketed range identifies that target in this specific run.

## Source-based assessment

This qualitative AI-assisted review inspected the main behavior and selected dependencies and callers against the supplied source snapshots. It is not an exhaustive claim-level score or independent human evaluation. The report uses repository-relative paths and original line numbers.

|ID|Evidence and assessment|
|---|---|
|C01|Click core.py 2235–2243 supports name fallback, missing-name error, chain check and registration.|
|C06|core.py 2504–2531 supports lookup and normalized retry. Correct the word “otherwise” after option parsing. If parse_args returns normally, execution still reaches NoSuchCommand. Line 2506 is the signature ending, while the initial name assignment is at 2507.|
|C11|core.py 1775–1845 supports positional assignment. At 1839–1845 partial values may be cleared during resilient parsing with extra arguments allowed. The opening blanket error claim needs that exception. partial_value builds BadArgumentUsage.|
|C15|core.py 1385–1446 supports the scanning and assignment sequence. The extra-argument error at 1436 also requires resilient parsing to be off.|
|C24|types.py 862–875 supports preserving UUID objects, stripping strings and reporting conversion failure.|
|H01|HTTPX _client.py 879–928 supports synchronous dispatch. The cleanup block applies after a response exists. Lines 1540 and 1583 belong to AsyncClient and should not be attributed to synchronous Client.send.|
|H06|_auth.py 139–142 supports Basic header construction. NetRCAuth and DigestAuth define their own helpers at 169 and 255. Their calls at 164, 195 and 217 are misleading matches for BasicAuth.|
|H11|_client.py 424–431 supports copying client headers before updating and returning the merge.|
|H17|_client.py 1594–1643 supports async dispatch. Synchronous sites 825 and 868 are misleading. For response.aread and response.aclose, prefer Response methods in _models.py 974 and 1065 over the ambiguous Request and BoundAsyncStream suggestions.|
|H21|_transports/default.py 96–118 supports lazy mapping, selection of the most specific match, chaining and re-raising unmatched exceptions.|
|J01|Jinja environment.py 1272–1292 supports async delegation and ordinary context creation and concatenation. No indexed callers is a limited observation.|
|J06|environment.py 1294–1315 supports the async-mode check, new context, async iteration and exception handling.|
|J11|parser.py 251–267 supports construction of the root conditional, elif list and optional else body.|
|J15|environment.py 956–978 supports checking for a loader, validating cached templates, updating globals and loading on a miss.|
|J21|parser.py 76–88 supports the line fallback and exception construction. Compiler self.fail calls should be attributed to CodeGenerator.fail in compiler.py 378, not Parser.fail.|

The caller lists reflect approximate static matching. Errors may originate in the indexed evidence itself. A source location can exist and still point to the wrong class or statement.

![Latency](charts/seconds.png)
![Tokens](charts/tokens.png)

## Design and next steps

The sample uses one selected symbol per repository and question category, five per repository. The system was given the target directly. This measures explanation generation separately from retrieval. One run per symbol and three projects limit generalization. Prompt temperature was 0.2 with a 2,048-token output cap. There was no additional model call during the audit.

1. Parse each comma-separated component, carrying the previous path only for bare numeric references. Keep malformed components as failures. Test repeated paths, mixed files, duplicates, malformed groups and out-of-range values.
2. Require the containing class to match for self and cls calls unless inheritance evidence supports another target. Separate ambiguous candidates from confirmed definitions.
3. Include explicit line numbers in prompts. Audit claim support separately from source existence. Repeat on a fresh sample before drawing conclusions about improvements.

## Reproduction

Run python docs/gemini/audit.py CodeMap_Gemini_Evaluation.zip evaluation_source_code.zip from the project root with Matplotlib installed. Use the original local archives. The script regenerates charts and audit CSVs. The two original summary files are preserved. Raw response checkpoints and third-party source files are excluded from this publication package.
