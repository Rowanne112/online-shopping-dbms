# Member C final acceptance record

Date: 2026-12-03 (Asia/Shanghai). The team contract is MySQL 8.0.31+ and PHP 8.1+ with mysqli/mysqlnd. Actual runtime: MySQL Community Server 8.0.46, PHP 8.4.28 and Python 3.13 on Windows. Lower supported version floors were not separately executed.

## 1 Database and SQL

The original 24 tests were rerun before the audit in a newly initialized isolated MySQL instance and all passed in 12.776 seconds; see baseline-24-tests.txt. The final revised script was imported from scratch into a different owned instance at 127.0.0.1:3320, schema member_c_test_4c2b0bda6ba5, data directory C:/Temp/member-c-audit-20261203-acceptance-b/data. No existing/shared database was used.

The DDL phase test actually executes CREATE TABLE first and confirms zero primary keys, then executes ALTER phases and confirms eleven primary keys and nine AUTO_INCREMENT columns. Final import metadata, not the phase-only scratch database's default collation, is the evidence for the deployed table definitions. All eleven final tables are InnoDB/utf8mb4_unicode_ci. The existing columns, relationship keys, seven explicit non-key indexes and two read views remain compatible with the C handoff.

| Table | Seed rows |
| --- | ---: |
| user | 12 |
| category | 10 |
| product | 12 |
| address | 11 |
| order | 12 |
| order_item | 24 |
| payment | 12 |
| favorite | 12 |
| cart | 12 |
| complaint | 10 |
| notice | 10 |

The database checks cover row counts, PK/AUTO_INCREMENT staging, foreign keys and ownership, invalid price/stock/quantity/status, unique payment and line keys, optional payment, historical product deletion, actual schema selection, totals and chronology. Thirteen read-only fixture probes cover all nine query categories, including inner/outer/self joins and UNION/INTERSECT/EXCEPT. They are C's seed-data checks, not E's final SQL report or query UI. Results are in evidence/fixture-results.json.

Order-Payment is consistently 1:0..1. Order and Complaint retain the explicit non-3NF dependencies described in normalization.md; composite FKs are not presented as a 3NF proof. That team decision remains open.

## 2 User module

The final suite contains **54 tests: 54 passed, zero failures, zero skips**, in **63.223 seconds**. The original 15 HTTP and 9 database test method names remain present. The expanded suite consists of 30 HTTP/configuration tests, 12 database tests, 3 pure input-rule tests, 5 actual PHP file-lock/state tests and 4 safety-refusal tests. The complete raw result is final-test-results.txt.

Coverage includes registration/hash storage, duplicates, malformed fields/actions, SQL injection, Unicode character/UTF-8 byte boundaries, strict phone syntax, CSRF, protected routes, role/status changes, Windows filename variants, session rotation/idle expiration/storage retention, abnormal logout methods, database lookup failure and old-cookie replay. Production checks cover missing configuration, disabled public demo credentials after rehash, ordinary new accounts, and rejection of demo/unmarked sessions before and after password rotation. A row-lock-coordinated race verifies that rehash cannot overwrite a concurrent password change.

Rate-limit tests use actual PHP processes and private files. They verify cross-cookie/case-insensitive limits, IP-wide limits, success clearing, expiry, corrupt/empty-state refusal, concurrent reservations, overlapping success/failure outcomes, stale-window settlement and preservation of committed blocked state. Complete temporary writes are synced and atomically renamed under a stable lock.

## 3 Test safety and reproduction

Do not run the mutating suites directly against a configured team database. The supported entry point creates a NEW owned MySQL instance, a randomly named disposable schema, a limited application DB account, three private PHP test services and run-local session/rate storage. The instance-root must not exist. It is never reused or recursively deleted by the runner.

```powershell
python tools/verify_member_c.py `
  --mysqld 'C:/Program Files/MySQL/MySQL Server 8.0/bin/mysqld.exe' `
  --mysql 'C:/Program Files/MySQL/MySQL Server 8.0/bin/mysql.exe' `
  --php '.local/php/php.exe' `
  --instance-root 'C:/Temp/member-c-audit-NEW-RUN' `
  --mysql-port 3320 --http-port 8110
```

Use actual local executable paths and free ports. The runner also supports PHP on PATH; the final run exercised that default after adding the portable runtime directory to PATH. Without --keep, owned processes stop even when tests fail. With --keep, they remain only after a successful run for browser inspection; private manifests record the owned PIDs. Data/log directories are retained for diagnosis.

Database changes require explicit opt-in plus a generated manifest/token, a nondefault loopback port, disposable schema namespace, owner marker, matching server UUID and actual data directory. Before HTTP requests, a generated private test router proves the live PHP PID, mode and actual database identity with a challenge/HMAC. This router exists only under ignored .local and is not a product endpoint. Redirects are subject to the same target ownership checks. Session-file/GC operations validate the manifest's exact run-local directory and PHP executable. Refusal tests verify remote/default/shared targets, bad tokens, foreign services and directory overrides are rejected before mutations.

## 4 Browser verification and screenshots

A real browser opened the final service at port 8110. A three-character Unicode password was rejected with the English custom message. A new customer, audit_new_customer, was then registered with a 24-code-point, 72-byte UTF-8 password and an international-format phone number. The browser displayed registration success, successfully signed in, displayed the new customer's actual profile, signed out and redirected a subsequent account.php visit to index.php. That user is local runtime evidence, not an extra seed record.

Desktop and mobile sign-in/registration were inspected. Mobile document content width equaled its 375 CSS-pixel viewport width. The viewport override was reset. The existing CSS layout was retained. The original six screenshots remain as earlier reference; final screenshots 07-16 are indexed in screenshots/README.md.

Database screenshots display actual recorded MySQL command-line output in a browser. They are explicitly not native Workbench/terminal screenshots. Complete unedited CLI output is supplied under evidence/, including the import; the import screenshot is a labelled excerpt. No query result was invented, and no screenshot was composited or edited.

## 5 Full source and material review

All first-party C PHP, JavaScript, tests, helper tools, SQL and English documents were reviewed, including unchanged files. Every PHP file in web, including preserved D scaffolding, passed php -l; auth.js passed node --check; every test/tool Python file passed compilation. Bootstrap/CSS layout and D's historical files were preserved. The fresh reviewer examined the whole working tree and identified additional isolation, concurrency and session issues; fixes and their regression evidence are recorded in review.md.

## 6 Delivery and open team decisions

The C-only ZIP and external/internal patch are generated from the same committed source list, excluding runtime state, credentials, private manifests, temporary router and internal planning files. Packaging checks source hashes, archive integrity and patch application against the verified remote base. The patch is ready for review; it is not an automatic merge or a whole-team final-acceptance certificate.

B/D/E and the group leader must confirm the normalization exception/decomposition choice. The group leader must update the stale root README. D must adapt the legacy queries/UI, add role/CSRF checks to new actions and then remove only the marked transitional route block. No teammate's module was replaced and no remote write was made.

The delivery tool was also exercised on Windows: git archive follows global core.autocrlf, so the verifier explicitly exports canonical committed bytes. ZIP CRC/byte checks and full patch application on a new repository at the remote base passed for all 65 delivered source files. Regenerate with python tools/package_member_c.py from a clean committed personal branch; the external verification JSON records the resulting commit and hashes.
