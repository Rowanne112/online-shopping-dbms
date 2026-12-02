# Member C integration handoff

## For B and the group leader

Use `sql/online_shopping.sql` and [the schema dictionary](schema.md) for final LDM/PDM work. There are eleven tables, 3NF-oriented separation of order headers, order lines and payments, and explicit keys and domain constraints. Confirm the final PDM against this implementation before integration. Model files and diagrams remain B's deliverable; this SQL was written manually from the documented shopping requirements.

The original `campus_trade` schema is retained only as historical reference. Do not mix `item` identifiers or Chinese condition values into the new `product` schema. Member C code uses a separate `online_shopping` database and can be reviewed on local branch `lizewen`.

## For D

Keep `require_once 'includes/auth_check.php';` at the beginning of every protected PHP page, before HTML output. The guard starts the session, loads the database, checks current user status and refreshes the current role on every request. It exports `$currentUser` and `$conn`. `db_config.php` also exports `db_connect(): mysqli`; prepared statements use `get_result()` and require mysqlnd.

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

The `home.php`, `admin.php` and `db_functions.php` historical implementations are preserved. Their entry routes currently redirect through the marked block near the end of `auth_check.php` so users do not reach incompatible SQL. After implementing Product CRUD, remove that block and update the successful login destination in `index.php` if desired. Keep `account.php` as a reusable authentication/profile landing page. The integrated shopping application is not represented as complete by the Member C delivery.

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

For set operators, confirm the actual team server version: native INTERSECT/EXCEPT require [MySQL 8.0.31+](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html), while the C schema only requires 8.0.16+. For earlier servers, E should use and explain equivalent EXISTS/NOT EXISTS operations. Do not count pending/cancelled orders as completed purchases unless a query explicitly intends that meaning.

## For A

Use [the English report section](report-section.md), [validation record](validation.md) and the six real browser captures under `screenshots/`. The screenshot captions and exact scope are included there. The task-wall C-1 deadline is 2026-12-05 and C-2 is 2026-12-10; the local implementation and validation were prepared on 2026-12-03. Only the group leader submits the final combined assignment.
