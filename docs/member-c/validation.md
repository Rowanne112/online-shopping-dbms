# Member C selected 3NF integration validation

Date: 2026-12-07 (Asia/Shanghai). Team base: 9c193c5a77e4bf8ac0b8d8b95523124a0ccab095 after merged B PR #3 and E PR #4. Runtime: Oracle MySQL 8.0.46, PHP 8.4.28 and Python 3.13 on Windows. The supported floors remain MySQL 8.0.31+ and PHP 8.1+ with mysqli/mysqlnd; the floor versions were not separately executed.

## 1 Database and SQL

The new script was imported from scratch into an owned instance at 127.0.0.1:3323, schema member_c_test_7dd9c0057834, data directory C:/Temp/member-c-3nf-20261207-green/data. No existing/shared database was migrated or reset.

Actual inventory: 11 tables, 64 base-table columns, 14 FKs, 11 PKs, 7 additional UNIQUE constraints, 12 CHECKs, 7 explicit workload indexes, 2 views, 1 trigger and 9 AUTO_INCREMENT columns. All tables remain InnoDB/utf8mb4_unicode_ci. The DDL-phase test executes the columns-only CREATE phase and confirms zero primary keys before ALTER adds all eleven keys and generated identifiers.

Seed counts remain user 12, category 10, product 12, address 11, order 12, order_item 24, payment 12, favorite 12, cart 12, complaint 10 and notice 10: 137 rows total. The retained INSERT values were compared during projection; all original order buyers and complaint order/author pairs are reconstructed and checked. v_order_summary retains derived buyer_id, line_count and line-price totals. Order-Payment remains 1:0..1.

The integration test imports B's unchanged review DDL into a separate owned probe schema and compares live column types/nullability/defaults/collations, keys/FK actions, CHECK clauses, workload indexes and trigger metadata. Only the five user-approved binary string comparisons differ in the trigger body. The views are also exercised by fixture/total/reconstruction queries. See [metadata](evidence/mysql-all-metadata.txt), [inventory](evidence/mysql-selected-inventory.txt), [fixture projection](evidence/fixture-projection.json) and [normalization](normalization.md).

## 2 Automated regression result

**62 tests passed, zero failures, zero skips, in 138.194 seconds.** Raw output: [final-test-results.txt](final-test-results.txt).

The suite retains all prior 54 tests: 30 HTTP/configuration, 12 database, 3 input-rule, 5 actual file/process rate-limit and 4 isolation-refusal tests. Eight new normalization/integration tests cover selected inventory, exact live B metadata, 137 rows/ownership reconstruction, referenced and unused address immutability, binary-equivalence edge cases, replacement/no-op/delete behavior, required FK/payment values and the unchanged E reports.

All original 24 baseline method names remain, with obsolete direct buyer/composite-ownership SQL adapted to the selected model. The existing price/quantity/status test now probes all twelve row CHECKs. Authorization is not attributed to an FK: D must check the authenticated caller against the derived owner.

The test-first run on the former schema ran 61 tests in 136.882 seconds and failed as expected on the changed inventory/keys/address behavior (22 reported failures, including subtests). [That red result](evidence/pre-integration-red-tests.txt) is diagnostic evidence, not current acceptance. The byte-comparison issue was independently reproduced on B's exact trigger before the user approved its correction; see [trigger-correction.md](trigger-correction.md).

The unchanged sql/member_e/demo.sql produced the exact same headers, rows and ordering as E's committed seed-results.tsv. C's thirteen probes also retain their deterministic results. C does not replace E's own query report or implementation.

## 3 Isolation and reproduction

Use a NEW nonexistent ASCII instance directory and free ports; do not run mutating suites directly against the team installation.

```powershell
python tools/verify_member_c.py `
  --mysqld 'C:/Program Files/MySQL/MySQL Server 8.0/bin/mysqld.exe' `
  --mysql 'C:/Program Files/MySQL/MySQL Server 8.0/bin/mysql.exe' `
  --php '.local/php/php.exe' `
  --instance-root 'C:/Temp/member-c-3nf-NEW-RUN' `
  --mysql-port 3323 --http-port 18150
```

Use actual local executable paths. The prepared portable PHP runtime is not distributed. The runner creates a new MySQL instance, disposable namespace, limited app account and three PHP services. It checks manifest/token, owner marker, UUID/data directory and nondefault loopback target. HTTP requests prove the live PHP process/configuration with a private HMAC router, and session/rate files are restricted to exact run-local directories. Probe CREATE/DROP/RENAME operations stay within that owned instance. No test safety guard was removed.

Without --keep, owned processes stop after either success or failure. The successful evidence run used --keep only for browser inspection. Runtime state, credentials, the manifest token and private router are excluded from Git and packaging. An initially unavailable Windows port was rejected before creating an instance; the run used an available HTTP range instead.

## 4 Real browser and screenshots

The final service at port 18150 registered c3nf_browser_20261207 with a 24-code-point, 72-byte UTF-8 password and +8613800009999. Sign-in displayed its actual Customer profile. Sign-out followed by account.php redirected to index.php. This runtime account was created after seed counts were exported and is not a fixture.

Desktop content/viewport both measured 1265 CSS pixels; mobile both measured 375, without horizontal overflow. The viewport override was reset. After resetting emulation, one stale form was correctly rejected by CSRF; a fresh page signed in normally. An administrator opened E's unchanged Receipt lines page on the normalized database and saw the expected four rows, including the historical 95.00 mouse price. All browser test tabs were closed after inspection.

Screenshots 17-24 are the current integrated run; 01-16 remain unchanged as earlier reference. Database screenshots display genuine recorded MySQL CLI text in a browser, not a native Workbench/terminal. Full unedited import, metadata and output are included. See [the screenshot index](screenshots/README.md).

## 5 Whole-change review and source checks

All thirteen PHP files under web passed php -l, including preserved D/E files. auth.js passed node --check; all test/tool Python sources compiled. All original test methods and sixteen screenshots were retained, and all twenty-four JPEGs verified. B/E sources/models/reports and D's historical code are unchanged. The auth module and CSS/UI have no source diff in this integration. Current local documentation links and Git whitespace checks are verified before delivery.

## 6 Delivery scope and remaining work

The C package contains a complete C snapshot and a follow-up patch against 9c193c5. It excludes B/E files, private runtime state and internal plans; archive/source hashes and isolated patch application are checked by tools/package_member_c.py. The external verification JSON records the actual delivery commit and hashes.

Historical December 3 acceptance and old schema metadata are preserved under [history/2026-12-03](history/2026-12-03/README.md); they do not certify this schema. B must synchronize the approved trigger body in its PDM/review DDL. D must implement request ownership checks, address replacement and shopping transactions before removing the legacy route block. This follow-up supplies a fresh-install script and tested fixtures, not an in-place shared-database migration or whole-team final submission.

The first final package check passed for 103 C source files and 64 changed patch paths, with no B/E replacement. A fresh read-only review found no blocking/Important issue; its Minor installer-privilege documentation finding was corrected. Regeneration after final documentation uses the new committed source SHA, recorded externally. The identity-verified owned MySQL instance and all three PHP services were shut down after browser capture; the separate evidence HTTP service was stopped too.

## Windows runner cleanup follow-up: 2026-12-08

A final port check detected the old expected-failure run's Windows mysqld serving child still listening on 3322 after its monitor had exited. That isolated instance was identity-checked and stopped. The runner now starts Windows mysqld with --no-monitor and stops only retained Popen handles, including before the first identity query succeeds. It never reconnects to a port for SQL SHUTDOWN. A still-listening test port causes a cleanup error; no foreign process is stopped. Retained data/log directories are diagnostic disposable state, not reusable instances.

Three additional real lifecycle probes passed: normal completion, deliberately failed business-test child, and injected first-identity-query failure. The first two initialized/imported a real MySQL 8.0.46 instance and started all three PHP services; the third failed before schema import/PHP start. Every corresponding port closed. The unittest child result was deliberately substituted only for these lifecycle probes; these are not a claimed rerun of the separate 62 business tests. See [the exact lifecycle record](evidence/runner-cleanup-regression.json). A read-only re-review confirmed the process-handle cleanup resolves the remaining issues. The Windows option is documented in the [MySQL manual](https://dev.mysql.com/doc/refman/8.0/en/server-options.html#option_mysqld_no-monitor).
