# Member C integration handoff

## For B and the group leader

Use `sql/online_shopping.sql` and [the schema dictionary](schema.md) for final LDM/PDM work. There are eleven tables, separation of order headers, order lines and payments, with explicit normalization exceptions in order and complaint, and explicit keys and domain constraints. Confirm the final PDM against this implementation before integration. Model files and diagrams remain B's deliverable; this SQL was written manually from the documented shopping requirements.

The original `campus_trade` schema is retained only as historical reference. Do not mix `item` identifiers or Chinese condition values into the new `product` schema. Member C code uses a separate `online_shopping` database and can be reviewed on local branch `lizewen`.

## For D

Keep `require_once 'includes/auth_check.php';` at the beginning of every protected PHP page, before HTML output. The guard starts the session, loads the explicitly configured database, checks current user status/demo-password policy and refreshes the current role on every request. Password hashes are removed before exporting $currentUser. It exports `$currentUser` and `$conn`. `db_config.php` also exports `db_connect(): mysqli`; prepared statements use `get_result()` and require mysqlnd.

Compatible session keys are `logged_in` (true), `user_id` (integer), `username` (string), `role` (`user` or `admin`) and `last_activity` (Unix seconds). For administrator-only routes, check the refreshed `$currentUser['role']` server-side and return 403 for ordinary users. The account role badge is not an authorization mechanism.

Add a logout form instead of a state-changing GET link:

```php
<form method="post" action="logout.php">
  <input type="hidden" name="csrf_token" value="<?= csrf_token() ?>">
  <button type="submit">Sign out</button>
</form>
```

New state-changing forms must validate `csrf_valid($_POST['csrf_token'] ?? null)` before processing input and use `escape_html()` when rendering user data. Registration and authentication live in `auth_functions.php`, separate from D's `db_functions.php` to reduce merge conflicts.

| Historical code | New contract |
| --- | --- |
| `item`, `item_id` | `product`, `product_id` |
| `buy_year`, `condition`, `location` | Removed; use `description`, `specification`, `stock`, `sku` |
| `v_item_browse` | `v_product_browse` |
| `order.item_id`, `order.amount`, `order.pay_method` | Multiple `order_item` rows; `v_order_summary.amount`; `payment.method` |
| Direct physical product deletion | Allowed only without order history; show an FK-friendly error or unlist the product |
| `sp_handle_complaint` | Legacy-only procedure; not part of the new schema |
| Old sold-item trigger | Removed; inventory must be managed atomically at checkout |

The `home.php`, `admin.php` and `db_functions.php` historical implementations are preserved byte for byte. Their existing item schema, Chinese text, old complaint procedure and cart/order assumptions are not Member C's completed shopping functionality. Their entry routes currently redirect through the marked block near the end of `auth_check.php` so users do not reach incompatible SQL. After adapting all invoked product/order/complaint SQL and translating the reachable UI, remove only that marked legacy-path block; keep the authentication/status/role checks above it. Add server-side admin checks and CSRF to D's state-changing actions, verify both customer/admin routes against online_shopping.sql, and then update the successful login destination in index.php if desired. Re-run the shared authentication tests and adjust their legacy-route expectation only when the replacement pages are demonstrably integrated. Keep `account.php` as a reusable authentication/profile landing page. The integrated shopping application is not represented as complete by the Member C delivery.

## For E

Use the new schema and seed data directly. Validation queries in tests check fixture coverage; they do not replace your own nine-query deliverable, explanations, query page or screenshots.

| Query scenario | Seed support |
| --- | --- |
| Single table, filter and sort | Listed/unlisted products, varying prices and stock, including zero-stock product 8 |
| Inner / outer / self join | Product-category-user, empty category 10 and users without orders, category parent-child links |
| Aggregate and dates | Twelve orders across November and December 2026; quantities and statuses differ |
| Subquery and correlated subquery | Users with different purchasing totals, products priced above/below category averages |
| Set operations | Favorites, carts and purchased products overlap but differ |
| Multi-table join | Buyer-order-order_item-product-category-payment path |
| Division | `user1` (ID 2) purchased all three products in Accessories (category 2) through paid/completed orders 1 and 2; other users did not |

For set operators, confirm the actual team server version: native INTERSECT/EXCEPT require [MySQL 8.0.31+](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html), and the whole team contract now requires the same minimum version, MySQL 8.0.31+. Earlier servers are outside this delivery contract; upgrading is required to run the supplied native set-operation probes. Equivalent EXISTS/NOT EXISTS expressions may be discussed separately by E. Do not count pending/cancelled orders as completed purchases unless a query explicitly intends that meaning.

## For A

Use [the English report section](report-section.md), [validation record](validation.md) and the screenshot manifest under screenshots/. The original six clear captures are retained as earlier UI evidence; the final audit adds fresh user-flow and recorded MySQL-client captures. The screenshot captions and exact scope are included there. The task-wall C-1 deadline is 2026-12-05 and C-2 is 2026-12-10; the local implementation and validation were prepared on 2026-12-03. Only the group leader submits the final combined assignment.


## Group leader notice and merge conditions

The latest GitHub check on 2026-12-03 found only main at 7cc2d9281a109aa82550fe5650e0cedee0148838, with no PRs or newer team commits. CONTRIBUTING.md requires a personal branch, a reviewed PR and changes limited to the assigned module. No remote write or message to the group has been sent by this audit.

**Please update the root README before integration.** Its quickstart still imports sql/campus_trade.sql, selects campus_trade and describes MD5-era credentials/configuration. Replace that quickstart with sql/online_shopping.sql, the common MySQL 8.0.31+ floor, explicit application credentials, APP_ENV=demo for public course accounts, and the Member C setup link. A concrete PR-ready summary is in PR.md; the shared root README is intentionally left for the group leader under the collaboration rule.

B, D and E must confirm the normalization decision in normalization.md. The present SQL preserves their field contract and honestly records two non-3NF relations. It is ready for a code-review PR after the recorded tests; it does not justify an unconditional whole-team 3NF/final-submission claim. B should preserve the primary-key ALTER/AUTO_INCREMENT staging if regenerating SQL from a modeling tool.
