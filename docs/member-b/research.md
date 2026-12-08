# Database research and optimization decisions

Reviewed on 2026-12-07; integration synchronized on 2026-12-08. This note uses primary MySQL, SAP and Microsoft documentation. The functional dependencies, design choices and experimental conclusions below are analyses of this project's own schema, not claims that those vendors endorse the project.

**Integrated state:** C completed PR #5. B now reads the current 64-column SQL directly, preserves a frozen 67-column input, and matches [the approved byte-exact trigger](../member-c/trigger-correction.md). The historical selection narrative is not a pending migration task.

## Sources and their application

| Reference | Primary source | Application here |
| --- | --- | --- |
| R1 | [Microsoft: database design basics](https://support.microsoft.com/en-us/access/database-design-basics) | Check non-key dependencies in Order/Complaint; distinguish consistency constraints from normalization. |
| R2 | [SAP PowerDesigner: relationships](https://help.sap.com/docs/SAP_POWERDESIGNER/1f914d86319d43b7b2402532666583c0/569b448601844d57afb95270c7b98c2b.html) | Preserve minimum/maximum participation, identifying links and the dominant Order end of the optional one-to-one payment link. |
| R3 | [MySQL: foreign key constraints](https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html) | A suitable supporting FK index is created or reused automatically. Remove the separate proposed idx_address_user declaration. |
| R4 | [MySQL: multiple-column indexes](https://dev.mysql.com/doc/refman/8.0/en/multiple-column-indexes.html) | Match composite-index prefixes to the actual category/status/price and buyer/time predicates. |
| R5 | [MySQL: clustered and secondary indexes](https://dev.mysql.com/doc/refman/8.0/en/innodb-index-types.html) | Retain short integer primary keys and avoid blindly adding the primary-key column to every secondary index. |
| R6 | [MySQL: CHECK constraints](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html) | Check enforcement/version requirements and test NOT NULL independently; a CHECK is not a replacement for mandatory columns. |
| R7 | [MySQL: trigger syntax](https://dev.mysql.com/doc/refman/8.0/en/trigger-syntax.html) and [comparison operators](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html) | Implement the proposed address update guard with OLD/NEW values and null-safe equality. |
| R8 | [MySQL: EXPLAIN](https://dev.mysql.com/doc/refman/8.0/en/explain.html) and [ORDER BY optimization](https://dev.mysql.com/doc/refman/8.0/en/order-by-optimization.html) | Capture real chosen access paths. EXPLAIN ANALYZE executes the read query; its timings here are not a production benchmark. |

## 1. Index declarations and measured scope

The selected schema retains seven explicit workload indexes. Address.user_id uses its FK-supporting index, confirmed by the [live inventory](evidence/optimization/normalized-address-indexes.txt). Removing the old separate idx_address_user declaration reduced duplicate declarations; it does not prove that two identical physical trees previously existed. See R3.

The current Order history index is (address_id,order_time). Customer history joins Address and may need sorting across several addresses. Index order follows the documented prefix rule; short integer primary keys keep secondary-key records compact. See R4/R5.

## 2. Normalization and the byte-exact correction

The historical Order duplicated the buyer determined by Address. Complaint duplicated the order/buyer determined by its Order Item. The current 64-column schema removes those copies; mandatory parent paths reconstruct their values. The historical 67-column SQL is now frozen separately. These are project-specific dependency conclusions using R1's framework.

C demonstrated that B's former null-safe string comparisons could accept case/accent/PAD SPACE variants under utf8mb4_unicode_ci. The approved fix casts both sides AS BINARY for recipient, phone, region, street and postal_code. B's generator, selected PDM and review DDL now match the current shared SQL. Numeric owner/identifier comparisons are unchanged. See [C's reproduction and decision](../member-c/trigger-correction.md), R7 and the current live checks.

All address edits insert a replacement row, including unused-address edits. No-op updates succeed, referenced-row deletion is restricted and unused addresses may be deleted. The trigger compares OLD/NEW values without an order-existence query. Request-level authorization remains an application task. Gift shipping or independent order-buyer semantics require another design.

## 3. Current verification

The synchronized runner initializes its own MySQL 8.0.46 instance and imports historical SQL, current C SQL and generated review DDL. The 59 checks compare metadata, retained fixture values, ownership reconstruction, keys/checks/indexes, byte-exact updates and E's nine unchanged reports. All eleven tables retain 137 rows. Independently generated timestamp defaults are excluded from cross-import value comparison; explicit fixture values are compared.

Seven contract regressions also verify current/history inputs, idempotence, conversion equivalence, DDL round-trip behavior, the trigger factory and duplicate declarations. An already-normalized input is returned unchanged. The ordinary audit compares selected files directly to current SQL and historical files to their frozen source; it is read-only by default and checks native hashes.

| Plan probe | Observed key | Access |
| --- | --- | --- |
| Historical category/status/price | idx_product_category_status_price | range |
| Historical recent products | idx_product_status_time | index |
| Historical title prefix | idx_product_title | range |
| Historical buyer history | idx_order_buyer_time | ref |
| Historical order status/time | idx_order_status_time | range |
| Historical payment status/time | idx_payment_status_time | range |
| Historical recent notices | none | ALL |
| Current buyer history | Order idx_order_address_time; Address PRIMARY | index / eq_ref |

The plans use small course fixtures without FORCE INDEX. A scan of the ten-row Notice table is an observation, not an error. JSON estimates and actual EXPLAIN ANALYZE execution information have different meanings. No production speedup or concurrency benchmark is claimed. See R8, [eight plans](evidence/optimization/explain-plans.json) and [actual catalog execution](evidence/optimization/catalog-explain-analyze.txt).

## 4. Owned-instance cleanup and evidence

Windows startup uses --no-monitor so the Popen handle represents the actual owned server. The runner verifies its data directory and UUID, stops only that handle, waits after terminate/kill and checks port closure. Cleanup does not reconnect as root to a potentially reused port. Successful evidence is written after cleanup; no existing XAMPP/shared instance is adopted.

The old 24-check record is retained under history/2026-12-07 and remains dated history. The current [validation record](evidence/optimization/validation.json) and [model audit](evidence/model-audit.json) identify the actual input source. Native fingerprints normalize CRLF to LF, and disabled assertions are refused by the audit. The report generator rejects absent or source-mismatched successful evidence.
