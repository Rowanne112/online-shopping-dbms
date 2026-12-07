# Database research and optimization decisions

Reviewed on 2026-12-07. This note uses primary MySQL, SAP and Microsoft documentation. The functional dependencies, design choices and experimental conclusions below are analyses of this project's own schema, not claims that those vendors endorse the project.

**Selection update, 2026-12-07:** Member B adopted the optimized 3NF design. The existing SQL pair remains a pre-integration reference. C follows [the integration checklist](C-integration.md); the selected pair is the target for D/E.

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

## 1. Remove a redundant explicit index

The selected 3NF design removes the explicit idx_address_user declaration and retains seven workload indexes. InnoDB supplies the FK-supporting user_id index, as confirmed by the [inventory](evidence/optimization/normalized-address-indexes.txt). This reduces redundant declarations; it does not imply that two duplicate physical indexes previously existed. See R3.

The current team schema remains aligned with Member C's script. The selected history index is `(address_id,order_time)` because the normalized Order no longer stores buyer_id. Buyer-history reads must join Address. They can need sorting across several addresses; this design does not promise an index-only global customer-time order. See R4/R5 and the captured normalized join plan.

## 2. Protect the assumptions behind the 3NF decomposition

Removing Order.buyer_id makes the historical buyer depend on Address.user_id. Allowing that value to change would silently change historical ownership. Editing the same row's recipient/street would also rewrite old shipping details. These are project-specific consequences of the dependency path; R1 supplies the normalization framework, not this business policy.

The selected design now contains one native PDM trigger, `trg_address_immutable`, mirrored in the review DDL. It rejects changes to any Address value or owner, allows a no-op update, and requires an inserted replacement row for edits. Referenced-row deletion is still blocked by FKs. Unreferenced address rows may be deleted. The trigger compares one row's old/new values; it does not rely on an order-existence query whose view of concurrently inserted orders would need additional locking analysis. The implementation follows R7.

The trade-off is deliberate: even an unused address is edited by replacement. This fits the current buyer-owned address semantics. Gift shipping or an independent order buyer requires a different model; do not extend the ownership semantics by assumption.

## 3. Validate rather than force index usage

The runner created a new owned Oracle MySQL 8.0.46 instance, checked its data directory/server identity, imported the 137 fictional source rows, created the normalized schema and copied all eleven tables' retained columns. It ran 24 successful checks, then stopped its own server. No shared database was used.

| Probe | Observed chosen key | Access type |
| --- | --- | --- |
| Category/status/price range | idx_product_category_status_price | range |
| Recent listed products | idx_product_status_time | index |
| Title prefix | idx_product_title | range |
| Current buyer history | idx_order_buyer_time | ref |
| Order status/date range | idx_order_status_time | range |
| Payment status/date range | idx_payment_status_time | range |
| Recent notices | none | ALL |
| Normalized buyer history | Order: idx_order_address_time; Address: PRIMARY | index / eq_ref |

The ten-row Notice table was scanned without a hint. These small-fixture plans are observations, not future guarantees. JSON row estimates differ from the actual execution information in EXPLAIN ANALYZE; no production speedup or concurrency result is claimed. See R8.

Evidence: [validation](evidence/optimization/validation.json), [all eight plans](evidence/optimization/explain-plans.json), [actual read execution](evidence/optimization/catalog-explain-analyze.txt).

## 4. Strengthen the modeling workflow

`verify_models.py audit` now performs a genuinely read-only audit. Updating model-audit.json requires `--write-evidence`. Native reopening records a line-ending-normalized file hash for each model; the audit rejects stale native evidence if the model changes. It also checks the selected trigger text/event/table, and refuses Python -O so disabled assertions cannot produce a false PASS.

The isolated runner compares the connected server UUID with its newly initialized auto.cnf. Its cleanup sends SHUTDOWN to that verified instance, waits for the process and checks port closure. This covers Windows MySQL's serving child as well as its monitor parent; a parent exit alone is not accepted as server shutdown. Successful evidence is written after cleanup.

The original course requires normalization to reduce redundancy; it does not literally require an unconditional all-tables-3NF claim. The supplied role assignment sets a stricter 3NF target for B. The compatible and normalized tracks are therefore retained separately, with their exact constraints and integration implications. This distinction follows the supplied requirements, rather than adding a new vendor requirement.
