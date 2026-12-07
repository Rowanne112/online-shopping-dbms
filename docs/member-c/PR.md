# Member C 3NF integration PR summary

Suggested title: Integrate Member B's selected 3NF schema and preserve user/query compatibility

## Result

Implement B's merged 64-column/14-FK contract in the shared fresh-install script: remove three redundant ownership fields and three supporting superkeys, replace the FKs and history index, derive buyer_id in the summary view, and retain all 137 fixtures. PKs remain ALTER-based with correctly staged AUTO_INCREMENT. Authentication and UI source are unchanged.

Add the immutable-address trigger with the user's explicit approval to compare five strings byte-for-byte. B's original body allowed a case-only edit under the selected collation. The exact approved difference and reproduction are in trigger-correction.md; B's model/review files remain untouched.

## Validation

- Test-first old-schema run demonstrated the missing selected behavior.
- Fresh real MySQL 8.0.46/PHP 8.4.28: 62 passed, no failures/skips, 138.194 seconds.
- Actual metadata comparison against a separate B schema, allowing only the five approved trigger substitutions.
- All 137 rows/ownership pairs, twelve row CHECKs and original authentication regressions pass.
- E's unchanged nine-query batch exactly matches its submitted output; Receipt lines also works in the browser.
- Desktop/mobile registration/login/logout, eight new screenshots, current CLI evidence and full source/material checks.
- C-only snapshot/follow-up patch use team base 9c193c5, excluding B/E replacements and private runtime files.

## Remaining team work

B must synchronize the approved trigger body in the selected PDM/review DDL. D must enforce request ownership, immutable-address replacement and checkout transactions before adapting/removing legacy-route interception. Existing retained-data installations need backup and a coordinated migration; this PR does not run one. E's code is already compatible and is preserved.

The existing user authorization to push and merge C follow-ups remains in effect. Publish through a personal-branch PR; do not push main directly. This integration does not claim the whole team project is complete.
