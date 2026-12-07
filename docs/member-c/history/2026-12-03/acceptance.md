# Member C final delivery acceptance

Date: 2026-12-03, Asia/Shanghai. Scope: Member C database and user module only.

## 1 Database and SQL

Eleven primary keys are now added through ALTER TABLE; the nine AUTO_INCREMENT columns are enabled afterwards. The final field/relationship contract, eleven tables, seven explicit non-key indexes, two views and 137 fictional seed rows are preserved. Order-Payment is 1:0..1 throughout the implementation and report. The common team floor is MySQL 8.0.31+.

The database suite checks staged DDL, constraints/ownership, optional payment, fixture counts, totals and chronology. Thirteen read-only fixture probes cover E's nine query categories without replacing E's assignment. [Actual metadata and outputs](evidence/mysql-all-metadata.txt) and [fixture results](evidence/fixture-results.json) are included.

Order and Complaint are **not strictly 3NF** under the stated dependencies. Composite foreign keys ensure consistent redundant values; they do not establish 3NF. [Normalization analysis](normalization.md) gives the exact dependencies and decomposition options. No team field contract was silently changed. B/D/E must decide whether to accept the disclosed exceptions or coordinate decomposition before a blanket 3NF claim.

## 2 User module

The PHP/MySQL/Bootstrap stack and existing CSS/UI remain. Password validation now agrees on Unicode code points and UTF-8 bytes; phone syntax, malformed actions and logout methods are explicit. Existing prepared statements, CSRF, escaping, session rotation, current status/role checks and idle expiration remain. New cross-session throttling handles concurrent attempts with window-bound tickets and atomic file replacement. Explicit DB credentials are required. Public demonstration credentials and demo-origin sessions are disabled outside explicit demo mode. Password rehash uses a compare-and-swap update to preserve concurrent password resets.

All first-party C source, including unchanged files, was reviewed. The complete review and additional findings/fixes are in [review.md](review.md).

## 3 Team integration

The latest GitHub commit check still found main at 7cc2d9281a109aa82550fe5650e0cedee0148838. Shared README/CONTRIBUTING, historical SQL and D's files remain unchanged. The group leader must update the root README from campus_trade.sql to online_shopping.sql and the new configuration/version requirements. [Handoff](handoff.md) explains the reusable DB/auth contracts and D's precise checklist for removing the temporary legacy-route block after adapting the incompatible SQL/UI.

## 4 Actual runtime and safety

The original 24 tests passed on a fresh isolated real MySQL instance before changes. The final fresh-instance run passed **54/54 tests, zero skips/failures, in 63.223 seconds**, on MySQL 8.0.46 and PHP 8.4.28. The supported minimum versions were not separately executed. [Raw final output](final-test-results.txt), [baseline](baseline-24-tests.txt) and [reproduction/safety details](validation.md) are included.

Mutating tests require generated ownership evidence, a disposable namespace, matching server UUID/data directory and a private live PHP identity handshake. They refuse default/shared/foreign targets and overridden storage directories before database, session or HTTP mutations. No existing team database was used.

## 5 Screenshots and English materials

Six original screenshots remain unchanged; ten final captures show desktop/mobile English forms, registration success, new-account login, post-logout interception and actual recorded MySQL import/structure/count/key output. The latter are transparently labelled browser displays of genuine CLI transcripts, not native Workbench/terminal screenshots. Complete output is retained. See [all screenshots](screenshots/README.md), [English report material](report-section.md), [schema dictionary](schema.md) and [setup](setup.md).

The browser really rejected a short Unicode password, registered audit_new_customer with a 24-code-point/72-byte password, logged in, logged out and intercepted another account-page request. That runtime account was created after seed counts were recorded and is not an added fixture.

## 6 Delivery and PR readiness

Run tools/package_member_c.py after committing. It generates MemberC_Database_User.zip and the byte-identical internal/external patch from committed C-only files, verifies archive CRC/bytes and hashes, applies the patch in a new local repository at the verified team base, and compares every applied file with the committed source. Runtime binaries/state, credentials, private manifests/router and internal planning files are excluded. The external verification JSON records the final commit and package hashes.

**Ready for a review PR**, with the normalization decision and leader/D integration actions explicit in [PR.md](PR.md). This is not unconditional whole-team grading acceptance or permission to merge. No main push, remote publication or automatic PR merge was performed.
