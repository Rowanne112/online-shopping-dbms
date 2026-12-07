# Shopping queries · Member E

These nine reports run against the seeded `online_shopping` database on MySQL 8.0.31 or later. The PHP page and the MySQL client execute the same nine SQL files.

## Run the demonstration

1. Follow the [project setup](../../README.md#local-setup) to import the schema into a fresh development database and start PHP in demo mode with `web/` as its document root.
2. Sign in at `http://127.0.0.1:8088/index.php` with the demo administrator account from the project README. From the same browser, open **[Shopping queries](http://127.0.0.1:8088/queries.php)**. The page requires an administrator because the reports include purchases and saved items from multiple customers.
3. Select a report in **Query index**. Each selection executes a read-only statement and displays its question, results and SQL. For a short presentation, start with **Restock queue**, compare the three sets in **Saved and in the cart**, then use **Receipt lines** and **Accessories buyers** to explain price history and purchases across orders.

To run the full demonstration in the MySQL client, start in the repository root. Use a database account with `SELECT` access to the shopping tables and views.

```sh
mysql -u YOUR_DB_USER -p --table online_shopping --execute="source sql/member_e/demo.sql"
```

To present one query, use its file path in the same command, for example `source sql/member_e/09_category_buyers.sql`. To compare an unchanged seed database with the recorded results, run the following in a POSIX shell. An empty diff means the headers, values and ordering match.

```sh
mysql -u YOUR_DB_USER -p --batch online_shopping --execute="source sql/member_e/demo.sql" | diff - docs/member-e/seed-results.tsv
```

## What to show

The examples below use the original course fixtures. Order status 1 means paid and status 2 means completed. Sales and receipts use the quantity and unit price recorded at checkout.

| Query | How it answers the question | What to point out on the seeded database |
| --- | --- | --- |
| [1. Restock queue](../../sql/member_e/01_restock.sql) | Filter a single product table to listed items with at most 30 units. Sort by stock and then SKU. | Yoga Mat comes first at zero. Laptop Stand appears at the inclusive cutoff of 30. The unlisted Skipping Rope has 20 units and is excluded. [Screen](screenshots/01_restock.png) |
| [2. Category directory](../../sql/member_e/02_category_directory.sql) | An inner join selects listings from active sellers. A self join finds each category's parent. Left joins retain root categories and categories with zero listings. Counting the matched product ID gives zero on an unmatched row. | Accessories has three direct listings under Electronics. Electronics and Travel each have zero direct listings. A root category has a NULL parent. [Screen](screenshots/02_category_directory.png) |
| [3. Sales by category](../../sql/member_e/03_category_sales.sql) | Group paid and completed lines by product category. Count distinct orders, sum units and line values, then apply `HAVING` to keep categories in two or more orders. Sort by sales and break ties by name. | Accessories leads with 4 orders, 6 units and 473.60. Two Accessories lines in order 1 count as one order. Home and Kitchen tie at 236.00. [Screen](screenshots/03_category_sales.png) |
| [4. Time to payment](../../sql/member_e/04_payment_timing.sql) | Select successful payments for qualifying orders placed from November 1 through December 31, 2026. Group by order year and month, take the earliest payment date and average the elapsed seconds in minutes. The upper bound excludes midnight on January 1. | November has eight orders and December has one. Both average 5.00 minutes to payment. [Screen](screenshots/04_payment_timing.png) |
| [5. Above-average orders](../../sql/member_e/05_large_orders.sql) | An independent scalar subquery computes the mean order total over all paid and completed orders in the summary view. Apply the same status filter to the outer rows and keep amounts strictly above that mean. | Only order 3 qualifies, at 4088.00 for a Notebook Computer and a Desk Lamp. [Screen](screenshots/05_large_orders.png) |
| [6. Lower-priced alternatives](../../sql/member_e/06_alternatives.sql) | For each listed, in-stock product, a correlated `EXISTS` checks for a strictly cheaper available product in the same category. Each result row identifies the original product that has an alternative. | Laptop Stand and Wireless Mouse each have USB-C Cable as a cheaper option. Desk Lamp also qualifies. A category with a single available product contributes no row. [Screen](screenshots/06_alternatives.png) |
| [7. Saved and in the cart](../../sql/member_e/07_shopping_sets.sql) | Compare user1's distinct product IDs. `UNION` takes either list, `INTERSECT` takes both, and `EXCEPT` subtracts the cart from favorites. Label the three results, stack them with `UNION ALL` and look up the product titles. | The union contains Mouse, Cable and Stand. The intersection contains Wireless Mouse alone. The difference contains USB-C Cable alone. [Screen](screenshots/07_shopping_sets.png) |
| [8. Receipt lines](../../sql/member_e/08_receipt_lines.sql) | Join buyer, address, order, line, product, category and payment. Select user2's paid or completed orders with a successful payment. The unique payment per order preserves one row per line. | Orders 3 and 11 each have two lines. The Wireless Mouse on order 11 cost 95.00 at checkout. Its current listed price is 99.90. [Screen](screenshots/08_receipt_lines.png) |
| [9. Accessories buyers](../../sql/member_e/09_category_buyers.sql) | Divide customer purchases by the set of all products directly assigned to Accessories. The two nested `NOT EXISTS` checks exclude a customer if any required product lacks a qualifying purchase. An explicit nonempty-set check returns zero buyers for an empty category. | Only user1 qualifies. Order 1 supplies Wireless Mouse and USB-C Cable. Order 2 supplies Laptop Stand. Repeated units of the same product cannot cover another product. [Screen](screenshots/09_category_buyers.png) |

## Verification and integration

The [recorded MySQL output](seed-results.tsv) contains all nine result sets in presentation order. The screenshots show the live PHP page on the same seed data. All nine displayed SQL statements and result tables were compared with their command-line counterparts on MySQL 8.0.46 and PHP 8.3.6. Guest access redirected to sign-in, a customer received HTTP 403, and an administrator could open all nine reports.

Ten additional checks used rolled-back changes on an isolated database. These covered missing and empty divisors, pending and cancelled purchases, repeated units, equal prices, unavailable alternatives, inactive sellers, the reporting window's upper bound and an order without a payment. The repository's existing suite ran 54 tests on Linux, with 53 passing and one Windows-specific filename check skipped.

The queries that identify a buyer follow `order.address_id → address.user_id`. The category and product joins use current catalog metadata, while order amounts use the line snapshots. On a separate database created from Member B's proposed 3NF review DDL at `c19d825`, projecting the same fixtures onto its columns produced identical results for all nine queries. The primary demonstration uses the schema from `main` at `d10b6f0`.
