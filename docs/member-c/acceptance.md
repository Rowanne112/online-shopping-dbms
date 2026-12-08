# Member C selected 3NF integration acceptance

Date: 2026-12-07 (Asia/Shanghai). Basis: the merged [B integration checklist](../member-b/C-integration.md), teacher's ALTER-key requirement and Member C's database/user scope.

## 1 Database and SQL

Implemented the selected 11-table, 64-column, 14-FK design. Removed Order.buyer_id and Complaint.order_id/complainant_id; replaced their FKs, three redundant superkeys and the history index. The two views remain, with buyer_id derived in v_order_summary. All 137 fixtures and retained INSERT values survive. Eleven PKs are added by ALTER before nine AUTO_INCREMENT columns. There are seven additional UNIQUE constraints, twelve CHECKs, seven workload indexes and one address trigger. Order-Payment remains 1:0..1.

## 2 User module

Authentication source, security controls, field/session interfaces and UI/CSS are unchanged. The complete existing HTTP/configuration/input/rate/session tests passed against the normalized database. The new model does not authenticate checkout/complaint requests; D must check the derived owner against currentUser.user_id.

## 3 Approved trigger difference and team integration

The user approved binary comparison of five address strings after the unmodified B trigger allowed a case-only edit under utf8mb4_unicode_ci. Ordinary changes, case/accent/trailing-space changes and owner changes now fail; byte-identical no-op updates and replacement insertion work. B must synchronize this body in the PDM/review DDL; B's files were preserved. See [the explicit correction](trigger-correction.md).

E's merged nine SQL files remain unchanged and their complete results match E's committed baseline. The root README, current schema dictionary, setup, report and [handoff](handoff.md) now describe the adopted paths and D's remaining work.

## 4 Actual runtime and regression

Fresh owned MySQL 8.0.46/PHP 8.4.28 run: **62/62 passed, zero failures/skips, 138.194 seconds**. All prior 54 tests remain; eight integration tests add exact live B metadata comparison, all row/ownership preservation, address rules and unchanged E output. The old-schema red run demonstrated the missing behavior before implementation. [Raw result](final-test-results.txt) and [reproduction/safety](validation.md) are included.

The shared database was not altered or reset. A retained-data installation needs backup and a separately coordinated migration. Minimum supported MySQL/PHP versions were not separately executed.

## 5 Real evidence and English materials

Eight fresh screenshots (17-24) record current inventory/structure/trigger, registration, new login, post-logout interception, mobile form and the existing E report. Original sixteen captures remain unchanged and dated as historical reference. Current database transcripts and the complete import are genuine recorded CLI output. [Screenshots](screenshots/README.md), [schema](schema.md), [normalization](normalization.md) and [English report material](report-section.md) agree with the selected design.

## 6 Delivery readiness

The reproducible ZIP contains C files and an internal patch identical to the external patch, based on the B/E-integrated team commit 9c193c5. It excludes B/E source replacements and private runtime state. Packaging verifies archive bytes/hashes and applies the patch in an isolated base repository, comparing every C file to committed source.

Ready for a C integration PR with the approved trigger correction visible. B's trigger-model synchronization and D's application/transaction work remain team follow-ups; C does not claim complete shopping-system acceptance.

A separate 2026-12-08 tool follow-up fixes Windows monitor cleanup. Three real lifecycle probes (normal result, intentional test-child failure and first-identity-query failure) passed with all ports closed; their deliberate test-child substitution is explicitly recorded and does not inflate the 62-test business result. See validation.md and evidence/runner-cleanup-regression.json.
