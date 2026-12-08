# Review of Member C's selected 3NF integration

The earlier full authentication/database audit is preserved under history/2026-12-03/review.md. This follow-up is scoped to the merged B checklist and existing team contributions.

| Review point | Resolution / evidence |
| --- | --- |
| Selected schema differs from deployed fresh-install SQL | Remove three fields and dependent constraints; exact live B metadata comparison confirms the selected types, defaults, key/action definitions, CHECKs and workload indexes. |
| Ownership copies disappear | Preserve every fixture and reconstruct all twelve order buyers and ten complaint order/author pairs through required parent joins. The summary view retains derived buyer_id. |
| Old tests assume stored buyer/composite FKs | Adapt those probes while retaining every original method; do not claim an FK authenticates a request. |
| B trigger's collation equality permits changed bytes | Reproduced an accepted case-only UPDATE on the original body; user approved five binary string comparisons. Ordinary/case/accent/space changes, no-op and replacement behavior are regression tested. B synchronization remains explicit. |
| E compatibility after schema projection | Execute E's unchanged batch and compare complete headers/rows/order with its committed baseline; also inspect the existing receipt page in the browser. |
| Earlier 54-test evidence is stale for this schema | Archive it as dated history, run 62 tests on a new real instance and add current screenshots/transcripts. |
| Old packaging base would collect teammates' files | Use the B/E-integrated base and an explicit C snapshot allowlist; verify a separate follow-up patch and protect B/E/D files. |
| Existing installations may contain real data | Supply a fresh-install script and migration prerequisites; do not reset or migrate any shared installation. |

Current validation: 62 tests passed without skips, full PHP/JS/Python checks and actual browser evidence. The previous user/auth security mechanisms and CSS remain unchanged. Scope boundaries and remaining B/D work are recorded in acceptance.md and handoff.md.

A fresh read-only final review found no blocking or Important issue. It independently compared the 125 literal fixture rows across ten tables, the unchanged payment-generating SELECT, both views, the five approved trigger substitutions and package scope. Its Minor installation-privilege finding was checked against the official MySQL manual and corrected in setup/root README: a qualified DBA may be required under binary logging; the Web account receives no SUPER privilege. The reviewer did not run mutating tests; the main implementer ran the actual 62-test and archive/patch checks.

Final runner follow-up: the Windows monitor could leave a serving child alive after failure. An intermediate cross-connection SQL shutdown approach was rejected in review and was never committed or published. The final implementation uses Windows --no-monitor and stops only owned Popen handles, including first-identity-query failure. Three actual lifecycle scenarios closed all ports; a read-only re-review found no blocking issue. The business SQL/auth/UI and the recorded 62-test result remain unchanged.
