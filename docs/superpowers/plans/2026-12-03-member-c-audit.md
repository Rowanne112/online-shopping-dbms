# Member C final audit implementation plan

**Goal:** Meet the six requested acceptance checks without changing the PHP/MySQL/Bootstrap stack, UI layout, other members' work or the existing database field contract.

**Authority:** The user's detailed review request and the course rubric; existing branch lizewen at 5785b17. Remote main is still 7cc2d92 and has no PRs as checked through GitHub.

## Database and SQL

- [x] Run and preserve the existing 24-test baseline in a new isolated real MySQL instance.
- [x] Move all eleven primary keys to ALTER TABLE, then enable the nine AUTO_INCREMENT columns after their keys exist. Preserve final columns, keys and relationships.
- [x] Verify all tables, constraints, indexes, views, seed chronology and all nine query fixture categories on MySQL 8.0.31+. Document exact functional dependencies and retained denormalization in order/complaint; no unapproved contract changes.
- [x] State Order-Payment as 1:0..1 throughout SQL, schema, report and handoff.

## User module and integration

- [x] Add regression tests before fixes for Unicode character/UTF-8-byte password boundaries, strict phone syntax, malformed actions, logout request methods, credentials/mode configuration and cross-session login failure throttling.
- [x] Keep existing security controls and UI. Reject malformed inputs consistently, permit only the documented HTTP methods, fail safely when rate storage is unavailable, and require explicit database credentials. Public demo hashes are permitted only in explicit demo mode.
- [x] Use file-backed atomic login throttling outside the web root, avoiding a twelfth table or third-party dependency.
- [x] Preserve D's legacy files and document why their entry points are temporarily blocked. Prepare a concrete group-leader README correction notice and PR body locally; do not message others, push main or merge.

## Test environment safety and evidence

- [x] Require a generated local test manifest, explicit opt-in, loopback/nondefault port, owned data-directory marker, server UUID and a disposable schema namespace before database/HTTP tests mutate anything.
- [x] A stdlib Python runner owns fresh schema creation, exact-target cleanup, PHP process/session/rate directories and evidence collection. No DROP/RENAME operations against arbitrary configured databases.
- [x] Run all original 24 tests plus boundary/regression tests. Capture raw SQL, import, metadata, invariant and test results.
- [x] Exercise the real browser at desktop/mobile widths; keep existing screenshots and capture fresh import/table/row-count evidence plus registration, new-account login and logout interception.

## Final review and delivery

- [x] Inspect every first-party source file and delivery document, including unchanged C files. Preserve third-party Bootstrap/license and teammates' files.
- [x] Perform fresh independent whole-change review, fix material findings and run the full checks.
- [x] Update all English documentation and acceptance checklist. State strict-3NF and integration decisions that require team confirmation.
- [x] Commit local lizewen changes, generate a reproducible C-only ZIP and identical external/internal patch, verify each archived file and dry-run patch on isolated remote-base files. Exclude credentials, runtime state, stale test output and unrelated files.
