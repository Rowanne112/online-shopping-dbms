# Member B tooling review and optimization

Reviewed on 2026-12-12 against main `3eec92d5f83c4d5d7ccdf0ec515b70e86f6fb767`. PR #7 is already merged. This follow-up improves B's code while preserving the delivered native models and report content. The shared SQL fingerprint remains `182ac1845d4fc69b114990dac838bd25e787993900edbc76ec9f3391cc0c0b0d` after CRLF-to-LF normalization.

## Confirmed faults corrected

| Fault | Correction |
| --- | --- |
| SQL comparison erased literal case, spaces and token boundaries. | A shared lexer preserves quoted bytes and distinct tokens while ignoring outside layout and keyword case. |
| Unknown ALTER clauses were ignored; duplicate columns/tables could overwrite definitions. | Parse statements once, reject unsupported grammar and duplicate declarations, and validate keys, FK targets/tuples/types, identities and index columns before generation. |
| Text inside a COMMENT could set nullability/default flags. | Parse column modifiers as tokens outside string literals. Reject duplicated or unknown modifiers. |
| Escaped/doubled quotes, delimiters and unbalanced lists were ambiguous. | Split only outside quotes/comments and check quote, list and delimiter termination. |
| Normalization annotated the caller's dictionary and located a view by list position. | Validate without mutation, transform a copy and select the summary view by its name. |
| Repeated parsing reread/reprocessed the same schema and imported native authoring dependencies. | Separate the schema reader from XML authoring. Cache four complete source payloads and return deep copies; same-mtime content changes still invalidate the cache. |
| Native dictionaries could hide duplicate codes; imported optimized Python bypassed assertions. | Reject duplicate native objects and incomplete reopening/cardinality records. Refuse `-O` at module import as well as CLI entry. |
| A global database-name replacement could change fixture values. | Rename only schema declarations and qualifiers outside strings/comments. |
| Raw TSV row comparison conflated NULL/text or row separators. | Compare typed JSON rows and split only actual newline record terminators, retaining Unicode separators inside values. |
| Per-table fixture operations created redundant MySQL client processes. | Batch projection inserts in a transaction, count tables together and compare grouped JSON rows. The successful eleven-table path removes 50 client starts; readiness retries vary. |
| File-write failures could leave mixed output/evidence. | Stage complete bundles before replacement, restore earlier targets on ordinary I/O failure, retain recovery files if rollback fails, and hash experiment companion files. |
| PDF export always decoded/rendered unchanged diagrams. | Validate native evidence and code/config/font/SQL/model/PNG/PDF fingerprints before reusing output. Damaged output or cache metadata triggers regeneration. |
| Report import loaded live files; an empty PASS record could produce a report. | Load context only when building, require positive complete test counts and server cleanup, and verify companion hashes when present. Publish text/Word together. |
| PowerDesigner used historical relationship definitions for selected models and could discard open documents. | Use each model's own schema and indexed reference maps. Preserve already-open B documents, reopen all saved native files and restore interaction mode in `finally`. |
| COM export errors could leave documents open or replace a valid PDF with partial output. | Close only owned documents on failure, restore settings and publish exported PDF/native evidence through atomic replacement. |

Shared modules replace the former duplicate parser/comparison/write logic. New validation and regression cases make unsupported input and failure behavior explicit.

## Performance measurements

The [raw timing record](evidence/hardening/performance.json) compares the previous main implementation with this version on the same Python 3.12.16 host and unchanged SQL input. Five alternating rounds of 200 parses measured a median **2.33s before / 0.97s after**, about **2.4 times faster** for repeated parsing. Cold uncached parsing was measured separately: a median 0.276s per 30 calls.

A fresh verified diagram export took **0.414s**; five fingerprint-validated reuse runs had a median **0.109s**, about **3.8 times faster**. Reuse preserves output hashes and mtimes. The cache is bounded, checks complete content rather than mtimes, and never returns a shared mutable schema object.

These are local tool timings on small course fixtures. They do not establish a production database speedup, web response-time improvement or concurrency benchmark.

## Verification

| Check | Result |
| --- | --- |
| B regressions | 50 pass; [raw output](evidence/hardening/regression-tests.txt). Covers source changes, quotes/comments, duplicate/unsupported DDL, invalid metadata, `-O`, typed rows, write/rollback failures, corrupted outputs and stale PDF caches. |
| Current native/model audit | PASS against the current SQL and pinned history; [record](evidence/hardening/model-audit.json). |
| Real database experiment | [59 checks pass](evidence/hardening/mysql/validation.json), 137 fixture rows, nine unchanged E reports, eight captured plans. Uses a new owned MySQL 8.0.46 instance. |
| Latest C/D integration | 77 tests pass, including E report compatibility; [raw output](evidence/hardening/integration-tests.txt). |
| Runner failure cleanup | [Two injected failures pass](evidence/hardening/runner-cleanup.json); owned ports close and successful evidence remains unchanged. |
| Full authoring | All native models generated/saved/reopened and 14 diagram views exported in an isolated checkout. Standalone diagram PDFs and the 13-page Word/PDF report generate successfully; [record](evidence/hardening/authoring-check.json). |
| Open-model protection | An unsaved test model remains open and unchanged when authoring is refused; interaction mode is restored. |
| Delivery preservation | Original native models, PNG/EMF figures, standalone PDFs and Word/PDF contribution retain their content; [combined validation](evidence/hardening/validation.json). |

Run ordinary regressions and the read-only audit from the repository root:

```powershell
python -B -m unittest discover -s tools/member_b -p 'test_*.py' -v
python tools/member_b/verify_models.py audit
```

Live-run/rebuild commands remain in the [detailed README](README.md). Runtime directories, credentials, private runner manifests and database data stay outside delivered files. Historical experiment records remain dated instead of being relabelled as new runs.

## Boundaries

The SQL reader supports the team's staged MySQL DDL and generated review script. It is not a general MySQL parser; unfamiliar grammar produces a clear error and must be added with regression coverage. File-bundle rollback handles ordinary I/O exceptions, not machine power loss. Cache fingerprints provide consistency checks rather than protection from an attacker who can edit both code and evidence.

The application schema and C/D/E source files are unchanged. Model field counts remain 11 tables, 64 columns and 14 FKs. The course's combined English report, finalized presentation and team packaging remain coordinated by their owners.
