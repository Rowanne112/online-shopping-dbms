# Shopping queries · Member E

Nine read-only analytical reports for the integrated 3NF `online_shopping` database on MySQL 8.0.31+, delivered through both the MySQL CLI and the hardened administrator-only PHP page (`web/queries.php`). Both entry points execute the exact same nine SQL files under `sql/member_e/`.

For the full performance benchmarks (`EXPLAIN ANALYZE`), code-reduction breakdown (-52.5%), edge-case & security audit, and infinite-time architectural re-evaluation, see the [Member E Engineering Review](engineering-review.md).

## Run the demonstration

1. Follow the [project setup](../../README.md#local-setup) to import `sql/online_shopping.sql` into a fresh MySQL 8.0.31+ database and start PHP in `APP_ENV=demo` mode with `web/` as its document root.
2. Sign in at `http://127.0.0.1:8088/index.php` with the demo administrator account (`admin` / `admin123`), then click **Reports** in the shared navigation bar or open `http://127.0.0.1:8088/queries.php`. Access is restricted to administrators because the reports inspect cross-customer orders, favorites, and carts.
3. Choose any report from **Query index**. Every selection executes inside a read-only transaction (`MYSQLI_TRANS_START_READ_ONLY`) with a 5-second `max_execution_time` guard and streamed row capping (`MYSQLI_USE_RESULT`), displaying the question, results, and exact SQL statement.

To execute all nine reports in the MySQL client from the repository root (using an account with `SELECT` access):

```sh
mysql -u YOUR_DB_USER -p --table online_shopping --execute="source sql/member_e/demo.sql"
```

To verify exact byte-for-byte parity against the recorded seed baseline in a POSIX shell (empty diff = exact match on headers, values, and ordering):

```sh
mysql -u YOUR_DB_USER -p --batch online_shopping --execute="source sql/member_e/demo.sql" | diff - docs/member-e/seed-results.tsv
```

## What to show

Order status `1` denotes paid and `2` denotes completed. Buyer attribution traverses the integrated 3NF ownership chain (`order.address_id -> address.user_id`), and monetary totals use checkout snapshots (`order_item.unit_price`).

| Query | Optimization & SQL design | Verified seed highlights |
| --- | --- | --- |
| [1. Restock queue](../../sql/member_e/01_restock.sql) | Single-table filter (`status = 1 AND stock <= 30`) sorted by `(stock, sku)`. | Yoga Mat appears first at stock `0`; Laptop Stand appears at the inclusive cutoff `30`; unlisted Skipping Rope (`stock = 20`) is excluded. [Screen](screenshots/01_restock.png) |
| [2. Category directory](../../sql/member_e/02_category_directory.sql) | Pre-aggregates active-seller listings by `category_id` (inner join) before self-joining parent categories and left-joining counts—eliminating outer `GROUP BY` and filesort (**1.58x–1.73x faster** at scale). | Accessories has 3 direct listings under Electronics; Electronics and Travel have `0`; root categories show `NULL` parent. [Screen](screenshots/02_category_directory.png) |
| [3. Sales by category](../../sql/member_e/03_category_sales.sql) | Groups paid/completed order lines by integer `product.category_id` first, applies `HAVING orders >= 2`, and defers the `category` join to surviving groups—eliminating wide `VARCHAR(64)` sort keys and InnoDB plan-flip cliffs (up to **3.14x faster**). | Accessories leads with 4 distinct orders, 6 units, and `473.60` (two Accessories lines in order 1 count once); Home and Kitchen tie at `236.00`. [Screen](screenshots/03_category_sales.png) |
| [4. Time to payment](../../sql/member_e/04_payment_timing.sql) | Half-open date window `[2026-11-01, 2027-01-01)`, strict ANSI `GROUP BY` expression, and temporal integrity guard (`p.paid_time >= o.order_time`) preventing negative elapsed-time corruption. | November has 8 orders and December has 1; both average `5.00` minutes to payment. [Screen](screenshots/04_payment_timing.png) |
| [5. Above-average orders](../../sql/member_e/05_large_orders.sql) | Single-pass materialized CTE with independent scalar subquery `(SELECT AVG(amount) FROM q)`—eliminating double `v_order_summary` materialization and two unused `address` joins (**2.15x–2.43x faster**). | Only order `3` qualifies at `4088.00` (Notebook Computer + Desk Lamp). [Screen](screenshots/05_large_orders.png) |
| [6. Lower-priced alternatives](../../sql/member_e/06_alternatives.sql) | Correlated subquery against a pre-aggregated per-category minimum price floor (`WITH f AS (...)`), dropping complexity from $O(N^2 / K)$ to $O(N)$ (**8.57x** at 300 items/cat, **28.4x** at 2,140 items/cat, >100x at higher density). | Laptop Stand (`129.00`), Wireless Mouse (`99.90`), and Desk Lamp (`89.00`) qualify; single-item categories and tied minimums are excluded. [Screen](screenshots/06_alternatives.png) |
| [7. Saved and in the cart](../../sql/member_e/07_shopping_sets.sql) | Streamlined native MySQL 8.0.31+ `UNION`, `INTERSECT`, and `EXCEPT` over a single `user1` lookup (-52% SQL lines). | Union returns Mouse, Cable, Stand; intersection returns Wireless Mouse; difference returns USB-C Cable. [Screen](screenshots/07_shopping_sets.png) |
| [8. Receipt lines](../../sql/member_e/08_receipt_lines.sql) | Index-driven 7-table join from `user2` through `address -> order -> order_item -> product -> category` plus successful `payment`. | Orders `3` and `11` each have 2 lines; Wireless Mouse on order `11` preserves checkout price `95.00` vs catalog `99.90`. [Screen](screenshots/08_receipt_lines.png) |
| [9. Accessories buyers](../../sql/member_e/09_category_buyers.sql) | Product-anchored relational division (`HAVING COUNT(DISTINCT oi.product_id) = (...)`) with deferred `user` lookup, reducing complexity from $O(|U| \cdot |P| \cdot |O_u|)$ to $O(|O_{cat}|)$ (**99x–107x faster** on the unmodified 3NF schema) while safely returning 0 rows on empty/missing categories. | Only `user1` (`user_id = 2`) qualifies across orders `1` and `2`; repeated units of one item cannot cover another. [Screen](screenshots/09_category_buyers.png) |

## Verification and integration

- **Automated test suite**: Verified via `tools/verify_member_c.py` on an isolated MySQL 8.0.46 + PHP 8.3.6 instance — **89 tests run (88 passed, 1 Windows-only filename skip, 0 failures)**, including `tests/normalization_test.py` (`test_member_e_unchanged_nine_reports_match_published_results`) and the 12 new SQL edge-case & HTTP security tests in [tests/member_e_test.py](../../tests/member_e_test.py).
- **Cross-schema compatibility**: All nine optimized queries produce byte-identical output matching [seed-results.tsv](seed-results.tsv) on both the integrated `sql/online_shopping.sql` (`3eec92d`) and Member B's `docs/member-b/sql/normalized_schema_review.sql`.
- **Browser & accessibility checks**: Verified live in headless Chrome 157 across all nine reports at 1280px desktop and 390px mobile viewports with zero horizontal overflow, zero console/CSP errors, and exact CLI-to-HTML table parity.
- **Code footprint**: Total Member E production code dropped from **320 lines to 152 lines (-52.5%)** by deleting the redundant 80-line `web/assets/queries.css` (converging cleanly onto the shared Bootstrap 5.3.3 + `auth.css` + `app.css` + `app_nav.php` stack) and simplifying SQL/PHP structure while strengthening runtime security.
