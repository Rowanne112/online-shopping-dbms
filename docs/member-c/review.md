# Member C independent review and fixes

A fresh reviewer inspected the changes from the team's initial scaffold through commit b2340b3. The review identified three Important and three Minor observations. All six were reproduced with behavior tests and corrected in one fix pass; none were deferred. The executor treated the latter three as required correctness fixes because they affected the promised session window, malformed-input behavior and valid temporal query fixtures.

| Observation | Correction and regression evidence |
| --- | --- |
| Database failure prevented logout | A valid logout POST validates CSRF and destroys its session before any database lookup. `test_logout_does_not_depend_on_database_availability` failed with 503 before the fix and passed after it. |
| Windows filename capitalization bypassed legacy redirect | The guard compares resolved executing-file paths using Windows-aware case handling. `test_mixed_case_legacy_routes_do_not_execute_old_queries` reproduces both legacy pages as an administrator. |
| Database test client ignored DB_NAME | Both the client connection and metadata query follow the selected schema. `test_database_selection_honors_db_name` uses a uniquely named scratch schema with a distinct marker value. |
| Session storage could be collected after 24 minutes | Storage retention is set to at least 1800 seconds, with dedicated-storage setup instructions. `test_session_storage_retains_full_idle_window` runs PHP's actual collector against a session file aged 25 minutes and verifies the user remains authenticated. |
| Array-shaped optional email was silently discarded | Registration rejects non-string values for every registration field before normalization. The invalid-registration test now includes an email array. |
| Some orders preceded product listing dates | Listing dates precede the seed orders. `test_orders_do_not_precede_product_availability` rejects impossible purchase chronology. |

Each regression was observed failing before its correction. The whole suite after the changes contains 24 tests. The reviewer did not inspect future Product CRUD, E's nine-query implementation or checkout transactions; their separate owners must integrate those behaviors, as described in handoff.md. No changes were made to D's preserved implementation files.
