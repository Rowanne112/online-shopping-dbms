# Member C full review and corrections

The final audit used the teacher's rubric, the user's six acceptance areas and the repository collaboration rules. A fresh reviewer examined all first-party C source, including the new tests/tools and unchanged C code. This is separate from the earlier delivery's six-issue review. No Critical issue was reported; Important issues were held for correction before PR readiness.

| Finding or requirement | Final correction and evidence |
| --- | --- |
| Primary keys declared in CREATE TABLE | All eleven PKs are added with ALTER TABLE; nine AUTO_INCREMENT columns are enabled only after their keys exist. The phase execution test checks the intermediate and final metadata. |
| Incorrect blanket normalization implication | normalization.md identifies address_id -> buyer_id in Order and order_item_id -> order_id -> complainant_id in Complaint. Fields are preserved and exceptions require team confirmation. |
| Password and phone boundaries | JavaScript/PHP agree on eight Unicode code points and 72 UTF-8 bytes. Phone syntax is explicit. Pure and real HTTP tests cover limits and Unicode round trips. |
| Malformed actions/logout methods | Invalid action values/shapes return 400, invalid CSRF 403, unsupported methods 405. Anonymous failures no longer claim an authenticated identity. |
| Missing login-frequency protection | Cross-session, case-insensitive user/IP and IP-wide fixed-window throttling; 429 with Retry-After; actual file/process concurrency tests. |
| Reservations erased or applied to another window | Each in-flight check owns a random ticket. Success clears confirmed user failures while preserving others' pending checks. Late settlements cannot consume a new window's tickets. |
| Truncation could discard committed failures | A stable separate lock protects complete synced temporary writes and atomic rename. Empty/corrupt existing state fails closed; blocked reads do not rewrite it. |
| Public demo credentials/default database login | Explicit DB account required; no implicit root/empty password. Demo passwords require explicit demo mode and remain blocked after rehash. Production accepts a proper new ordinary account. |
| Demo session migration after password rotation | Login records authentication mode and demo-credential use. Production rejects demo-origin and old unmarked sessions, even after the stored password changes. |
| Concurrent password rotation overwritten by rehash | Rehash UPDATE compares the previously verified hash; a lost race rejects authentication. An actual MySQL row lock coordinates the regression. |
| Arbitrary test DB/HTTP/filesystem target | Manifest/token, UUID, data directory, namespace, private PHP ownership handshake and exact private storage checks precede mutations. Foreign HTTP service and directory-override tests exercise refusal. |
| Runner default PHP path and local-config fallback | Executables are resolved once via PATH; missing-credential service uses explicit empty overrides. The default PHP lookup was exercised in the final full run. |
| Version/document drift | All delivered C materials use MySQL 8.0.31+. Historical internal plan floors were aligned as well. Root README correction remains with the group leader. |

All original 24 tests were retained. Final evidence: 54/54 passed, no skips; raw output and browser/CLI records are attached. No source claim depends on a second reviewer rerunning destructive tests; the fresh reviewer stayed read-only, and the implementer exercised the full regressions on a newly owned instance.

The reviewer did not certify minimum runtime versions, inspect the final archive/browser captures, or complete D/E implementation, final LDM/PDM files or the team's strict-3NF decision. The implementer separately inspected the browser captures and archive/source consistency. The remaining team decisions are explicit in handoff.md and normalization.md. There are no deferred code findings in this delivery; teacher-wide strict-3NF compliance is not claimed.
