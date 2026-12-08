# Member C integration checklist: selected 3NF design

Decision: on 2026-12-07, Member B selected the optimized 3NF model for the modeling handoff. This is the target contract for C/D/E. The shared `sql/online_shopping.sql` still implements the earlier schema until C's follow-up integration. This PR supplies B's models, documentation and review DDL; it does not claim an applied database migration.

Start with the [selected LDM](https://github.com/Rowanne112/online-shopping-dbms/blob/c19d825b57ff2b677fff642f0e39c0bfb56fb71e/models/member-b/normalization/OnlineShopping_3NF.ldm), [selected PDM](https://github.com/Rowanne112/online-shopping-dbms/blob/c19d825b57ff2b677fff642f0e39c0bfb56fb71e/models/member-b/normalization/OnlineShopping_3NF.pdm), [selected dictionary](https://github.com/Rowanne112/online-shopping-dbms/blob/c19d825b57ff2b677fff642f0e39c0bfb56fb71e/docs/member-b/data-dictionary.md) and [review DDL](https://github.com/Rowanne112/online-shopping-dbms/blob/c19d825b57ff2b677fff642f0e39c0bfb56fb71e/docs/member-b/sql/normalized_schema_review.sql). The review DDL creates a new `member_b_normalized_review` database, without fixtures. It is a structural reference for C's script, not an ALTER migration or a replacement for C's complete deliverable.

## 1. Exact schema changes

| Item | Current shared SQL | Selected contract |
| --- | --- | --- |
| Order buyer | `order.buyer_id` stored alongside address_id | Remove buyer_id; derive it from `order.address_id -> address.user_id`. |
| Complaint order | `complaint.order_id` | Remove; derive it from `complaint.order_item_id -> order_item.order_id`. |
| Complaint author | `complaint.complainant_id` | Remove; derive the buyer through Order Item -> Order -> Address. Only an order's buyer may submit a complaint. |
| Address ownership FK | `fk_order_address_owner(address_id,buyer_id)` plus `fk_order_buyer(buyer_id)` | Replace both with `fk_order_address(address_id) -> address(address_id)`, RESTRICT. |
| Complaint FKs | `fk_complaint_line(order_item_id,order_id)` and `fk_complaint_buyer(order_id,complainant_id)` | Replace both with `fk_complaint_order_item(order_item_id) -> order_item(order_item_id)`, RESTRICT. |
| Redundant UNIQUE constraints | uq_address_owner, uq_order_buyer, uq_order_item_parent | Remove these three composite superkeys after replacing their dependent FKs. All primary keys remain. |
| Buyer-history index | idx_order_buyer_time(buyer_id,order_time) | Replace with idx_order_address_time(address_id,order_time); use the FK-supporting Address.user_id index for the join. |
| Address history | Application-only preservation rule | Add the exact `trg_address_immutable` BEFORE UPDATE trigger from the selected PDM/review DDL. |
| Order summary view | Reads o.buyer_id | Join Address and expose a.user_id AS buyer_id, retaining the view's buyer_id output name. |

The resulting inventory is **11 tables, 64 columns, 14 FKs, 11 PKs, 7 additional UNIQUE constraints, 12 CHECK expressions, 7 explicit workload indexes, 2 views and 1 trigger**. The baseline is 67 columns, 16 FKs and 10 additional UNIQUE constraints. Automatic FK-supporting indexes are not included in the explicit workload-index count.

Keep `UNIQUE(order_id,product_id)` on Order Item and `UNIQUE(payment.order_id)`. Preserve all existing mandatory values, types, defaults, twelve CHECK expressions and remaining FK actions. Do not add another idx_address_user merely to duplicate an adequate supporting index. The Product browse view does not change.

## 2. Shared script, fixtures and existing data

In `sql/online_shopping.sql`, update the table definitions, ALTER constraints, index declarations and v_order_summary. Use the review DDL's exact definitions and keep the deployed database name `online_shopping` in C's complete script.

Update the INSERT column lists and matching values:

- `INSERT INTO order(...)`: remove buyer_id and its corresponding value from each row.
- `INSERT INTO complaint(...)`: remove order_id and complainant_id and their corresponding values.
- Keep every existing record and primary-key relationship. No other fixture column is removed.

The isolated reconstruction preserved **137 rows across all eleven tables**. For a fresh course demo database, C can regenerate and import the complete script with projected fixtures. If retaining an existing database, make a backup and validate the old ownership paths before writing a separate migration. Drop dependent FKs before dropping their supporting superkeys/columns, replace the history index, refresh the view, and establish the address rule before enabling application writes.

These read-only checks run against the **old** schema; both counts must be zero before removing the redundant copies:

```sql
SELECT COUNT(*) AS inconsistent_order_buyers
FROM `order` o
LEFT JOIN address a ON a.address_id=o.address_id
WHERE a.address_id IS NULL OR a.user_id<>o.buyer_id;

SELECT COUNT(*) AS inconsistent_complaints
FROM complaint c
LEFT JOIN order_item oi ON oi.order_item_id=c.order_item_id
LEFT JOIN `order` o ON o.order_id=oi.order_id
LEFT JOIN address a ON a.address_id=o.address_id
WHERE oi.order_item_id IS NULL OR o.order_id IS NULL
   OR a.address_id IS NULL OR c.order_id<>oi.order_id
   OR c.complainant_id<>a.user_id;
```

## 3. Required history and authorization behavior

All Address values and its owner are immutable on UPDATE, even for an unused address. Insert a replacement row for an edit; existing orders continue to reference the old row. A no-op UPDATE succeeds. FKs prevent deletion of a referenced address; an unused address may be deleted.

Removing buyer_id does **not** let the database authenticate a checkout request. D must verify that the chosen Address belongs to the current authenticated user. Similarly, complaint authorization follows the line's order to its address owner before insertion. These request-level checks cannot be replaced by a FK to any existing address/line.

For customer history and authorization, use the selected path, for example:

```sql
SELECT o.order_id,a.user_id AS buyer_id,o.status,o.order_time
FROM `order` o
JOIN address a ON a.address_id=o.address_id
WHERE a.user_id=?
ORDER BY o.order_time DESC,o.order_id DESC;
```

The user table, password hashes, role/status fields and registration/login/logout field contracts do not change. C should rerun their existing authentication checks after database integration; no authentication rewrite is implied by this schema decision.

## 4. C's tests and documentation to update

| File / material | Required work |
| --- | --- |
| tests/database_test.py | Replace INSERTs using removed columns; update direct buyer joins; replace obsolete composite-ownership-negative probes with selected FK/reconstruction tests. Keep payment optionality, totals, quantity/price rules and fixture-count checks. |
| tests/fixture_queries.py | Adapt aggregate_group_order, multi_table_join and division to join Address for buyer identity. Keep their meanings and deterministic results. These remain C's probes, not E's submitted query demo. |
| Database metadata assertions / snapshots | Record 64 columns, 14 FKs, 7 additional UNIQUE constraints and the one trigger; retain eleven tables and twelve CHECKs. |
| docs/member-c/schema.md and normalization.md | Publish the selected field contract/dependency paths; replace the old Order/Complaint normalization-exception explanation with the adopted design and immutable-address rule. |
| C's acceptance results/screenshots/report text | Recreate from the integrated schema and label the new run. The old 54-test result describes the old schema, not automatic acceptance of the new one. |
| Root README | Coordinate the selected schema/counts and setup with the group leader. |

Add or preserve checks for:

- All eleven tables/137 fixture rows survive, with no buyer/complaint reconstruction mismatch.
- Changes to Address.user_id or shipping values fail; no-op updates and inserted replacement addresses succeed.
- Referenced address deletion and orphan order/complaint references fail.
- Successful payments require their reference/time; only one payment row is permitted per order; an unpaid order can exist.
- Product price, line quantity, mandatory values and all existing row CHECKs remain enforced.
- v_order_summary retains the buyer_id read projection and line-derived totals.

B's [24-check isolated run](https://github.com/Rowanne112/online-shopping-dbms/blob/c19d825b57ff2b677fff642f0e39c0bfb56fb71e/docs/member-b/evidence/optimization/validation.json) validates the selected schema/fixtures and eight plans. It does not replace C's integrated authentication regression, D's transaction/authorization checks or E's query demonstration.

## 5. Integration order

1. Review/merge the B design PR and use the selected 3NF pair as the target contract.
2. C updates the shared SQL, projected fixtures, fixture probes and schema documentation in a follow-up branch; imports and reruns their acceptance checks.
3. D/E use the selected ownership joins and field lists for ongoing work. D implements request-level ownership checks and address replacement; E writes the graded nine-query demonstration against that same schema.
4. A/group leader use the selected model figures and report, then verify the combined system before final submission.
