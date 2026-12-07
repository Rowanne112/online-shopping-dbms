# Member C integration handoff after B's 3NF selection

The team base for this follow-up is 9c193c5 (B PR #3 and E PR #4 merged). The current complete fresh-install script is sql/online_shopping.sql, database online_shopping. It implements B's selected 11-table/64-column/14-FK contract, including the approved [byte-exact trigger correction](trigger-correction.md). Read [schema](schema.md), [normalization](normalization.md) and [setup](setup.md).

## For B and the group leader

The selected models are models/member-b/normalization/OnlineShopping_3NF.ldm and OnlineShopping_3NF.pdm. C removes Order.buyer_id and Complaint.order_id/complainant_id, replaces their FKs, removes the three redundant composite superkeys, replaces the order-history index, adds the address trigger and refreshes v_order_summary. All existing fixture records and retained INSERT values survive.

The only approved deviation from B's review DDL is binary comparison of the five address strings. B must synchronize that body in the selected PDM/review DDL. C preserves B's model/document/tool files. B's historical generation/optimization tools assume the old 67-column input; reproduce their old evidence from the recorded baseline rather than treating that run as a verification of the new shared script.

This delivery updates a fresh-install script; it does not run an ALTER migration on any existing/shared database. Existing installations require a backup, the two old-schema ownership consistency checks in B's checklist, a coordinated migration of dependent FKs/indexes/views and verification before writes resume. Recreating a disposable course demo must use a new instance/schema, never an unverified DROP against a shared target.

## For D: database ownership and history

Use Address to derive an order buyer:

```sql
SELECT o.order_id,a.user_id AS buyer_id,o.status,o.order_time
FROM `order` o JOIN address a ON a.address_id=o.address_id
WHERE a.user_id=?
ORDER BY o.order_time DESC,o.order_id DESC;
```

Before checkout, require the chosen address_id to belong to the authenticated currentUser.user_id, using a prepared SELECT with both identifiers. Create the order, lines and pending payment in a transaction, validate nonempty lines and manage stock atomically. An FK to any existing address is not request-level authorization. A changed address is a new row; even an unused address cannot be edited in place.

Before accepting a complaint, verify its order_item_id through this ownership path:

```sql
SELECT oi.order_item_id
FROM order_item oi JOIN `order` o USING(order_id)
JOIN address a USING(address_id)
WHERE oi.order_item_id=? AND a.user_id=?;
```

Insert only the selected complaint fields. Do not write the removed order_id/complainant_id fields. The view v_order_summary retains buyer_id as a derived read column, together with line_count and amount. Order-Payment remains 1:0..1; all seed orders have one simulated payment but the FK does not require one.

## For D: unchanged authentication interface and route boundary

Require includes/auth_check.php at the top of each protected page before output. It exports currentUser and conn, rechecks current role/status/demo policy and strips password hashes. db_connect(): mysqli remains available. Existing session keys logged_in, user_id, username, role and last_activity remain, with the security-origin markers maintained by the login flow.

Administrator routes must check the refreshed role server-side. State-changing actions must validate csrf_valid(...), render user values with escape_html() and use prepared statements. A logout form POSTs csrf_token to logout.php; GET is a confirmation, not a mutation. Keep auth_functions.php separate from D's db_functions.php.

home.php, admin.php, db_functions.php, style.css and campus_trade.sql remain historical and unchanged. They still use item fields, the former single-product order structure, Chinese UI and legacy complaint procedures. The marked executing-file interception block at the end of auth_check.php prevents those routes from running incompatible SQL. D should adapt every invoked query/UI/action to Product and the selected 3NF joins, verify customer/admin authorization and CSRF, then remove only that marked block. Keep the authentication checks. account.php remains a valid user landing page.

## For E

E's merged reports already derive buyers through Address. C does not rewrite them. The integration suite executes the unchanged sql/member_e/demo.sql and compares its complete headers/rows/order with docs/member-e/seed-results.tsv. C's thirteen fixture probes retain their original meanings/results after adapting ownership joins.

The common server requirement is MySQL 8.0.31+ for native INTERSECT/EXCEPT. Use line quantities and historical unit prices, and define deliberately whether pending/cancelled orders belong in a query. E's own report/UI, screenshots and edge-case evidence remain E's work.

## For A

Use the current [report section](report-section.md), [acceptance record](acceptance.md), [validation](validation.md) and [screenshot index](screenshots/README.md). The December 3 evidence belongs to the earlier 67-column schema. The new run must be used for the integrated selected schema. B's selected figures and C's SQL now use the same field/relationship contract, with the explicitly disclosed trigger-body correction for B to synchronize.

The root README is coordinated with the current script/setup. The team still needs D's shopping transactions, combined demonstration/report and group-leader final submission. No C database/auth check substitutes for whole-application acceptance.
