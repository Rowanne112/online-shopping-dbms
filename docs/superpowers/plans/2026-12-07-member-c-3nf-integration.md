# Member C selected 3NF integration implementation plan

**Goal:** Integrate the merged B contract without changing user/auth interfaces, UI or B/D/E deliverables.

**Spec:** docs/member-b/C-integration.md and sql/normalized_schema_review.sql at B commit c19d825; team base 9c193c5 after E PR #4.

**Architecture:** Project the existing fixtures onto B's selected schema; derive ownership through Address and Order Item. Keep ALTER-based keys and the isolated real MySQL test boundary. Update C evidence and documentation after actual verification.

## Database and tests

- [x] Add contract, immutable-address, reconstruction and payment/domain regressions; demonstrate failure against the old SQL on a new owned instance.
- [x] Remove order.buyer_id, complaint.order_id/complainant_id and three redundant UNIQUE constraints; replace dependent FKs/history index and v_order_summary; import B's selected trigger.
- [x] Preserve all fixture rows and remaining column/key/default/CHECK contracts; compare live metadata against B's actual review schema.
- [x] Adapt C's buyer-dependent query probes and obsolete negative tests; exercise E's unchanged nine SQL files as read-only compatibility checks.

## Evidence and delivery

- [x] Rebuild in fresh owned MySQL, run all authentication and expanded DB regressions, export actual metadata/results and inspect real browser behavior.
- [x] Preserve earlier captures/results as dated historical evidence; add current schema/trigger/user-flow captures.
- [x] Update C schema/normalization/setup/handoff/report/acceptance and root README with adopted 3NF paths and D authorization responsibilities.
- [x] Repair C packaging scope/base for the now-integrated B/E repository; verify C-only archive and patch application without replacing B/E files.
- [x] Review diff, run source/material checks, commit and publish through a PR using the user's existing push/merge authorization; do not push main directly.

## Review focus

- Exact B metadata, including all remaining mandatory fields and FK actions, must match on a real server.
- Address-owner derivation is not HTTP authorization; keep D's request-level checks explicit.
- No-op address updates, referenced deletion, replacement rows and unused-address edits have distinct outcomes.
- Prior 54-test evidence and old schema screenshots must not be represented as current acceptance.
- Package filtering must exclude B/E sources and private runtime state; the patch uses the new team base.

Ruling: The user approved byte-exact comparisons for the five Address strings after a live reproduction of B's collation loophole. B files are preserved; PDM/review-DDL synchronization is a B follow-up. No shared database migration is attempted.

Follow-up: PR #5 merged the selected schema. Final Windows lifecycle cleanup was corrected with --no-monitor and owned process handles; three real lifecycle probes passed. The source/data contract and original 62-test business result are unchanged.
