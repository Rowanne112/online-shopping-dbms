# Member C PR ready summary

Suggested title: Complete database DDL and harden the English user module

## Result

Member C supplies an eleven-table shopping schema with primary keys added through ALTER TABLE, staged AUTO_INCREMENT, existing relationship constraints/indexes/views and fictional fixtures. The English PHP user flow retains its UI and security controls while fixing validation, throttling, configuration, session migration and test isolation boundaries.

## Validation

- Original 24 tests rerun before changes: 24 passed.
- Final fresh MySQL 8.0.46/PHP 8.4.28 run: 54 passed, zero failures/skips.
- Full PHP/JS/Python checks, real desktop/mobile browser exercise and recorded MySQL client evidence.
- C-only package/patch source consistency and isolated remote-base patch application checked during delivery.

## Required team review

- B/D/E: Order and Complaint retain documented non-3NF dependencies. Agree on the exceptions or a coordinated decomposition before a blanket 3NF claim. No field removal was silently applied.
- Group leader: root README still points to campus_trade.sql and the obsolete configuration. Update it to online_shopping.sql, MySQL 8.0.31+, explicit application credentials and APP_ENV=demo for course accounts. Use docs/member-c/setup.md as the quickstart.
- D: port the preserved home/admin SQL and English UI, keep the shared auth guard and add action-level role/CSRF checks, then remove only the marked legacy-route interception block.

## Scope and readiness

Local branch: lizewen. Remote base checked: main at 7cc2d9281a109aa82550fe5650e0cedee0148838. This is ready to open a review PR with the decisions above visible; it is not approval to merge or a complete team submission. No main push, remote publication, PR creation/merge or task-wall edit is performed automatically.
