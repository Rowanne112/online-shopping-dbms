# Harden and speed up Member B modeling tools

The former parser could silently ignore DDL or duplicate columns, the auditor erased case/spacing inside quoted literals, and normalization could modify its input or overwrite the wrong view. Fix those faults while retaining the integrated 11-table / 64-column / 14-FK design.

- Extract a shared SQL lexer and one-pass schema reader. Reject unsupported statements/modifiers and invalid key/FK/type definitions. Keep the existing `build_models` import API compatible.
- Cache complete source content with independent returned copies; compare SQL tokens without changing literal values. Reject duplicate native codes and incomplete reopening evidence, including when the auditor is imported with Python `-O`.
- Batch fixture copy/count/comparison calls, use typed JSON rows, and rename schema identifiers without changing fixture strings. Centralize generated-file publication with rollback and evidence hashes.
- Reuse unchanged PDFs after validating every input/output fingerprint. Keep report import free of disk reads, preserve open PowerDesigner documents, select the correct historical/current relationship schema and restore COM settings on error.

Validation: 50 B regressions, 59 isolated MySQL 8.0.46 checks, 77 latest C/D integration tests including unchanged E reports, two injected runner failures, and a complete isolated PowerDesigner rebuild plus 13-page Word/PDF export. The delivered native files and Word/PDF content remain unchanged. Repeated parsing measured 2.33s to 0.97s per 200 calls; verified PDF reuse measured 0.414s to 0.109s on this host. These are tool timings, not application/database throughput claims.

Only B-owned tools, documentation and evidence change. No shared SQL, C/D/E implementation, model fields or application schema change is requested. Detailed limits, reproduction and raw records are in `docs/member-b/tooling-hardening.md`.
