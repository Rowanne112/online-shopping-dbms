# Member D acceptance and integration — Product CRUD

> Owner: D (group leader) · Entity: **product** · Date: 2026-12-08
> English UI, buttons and errors. Canonical schema is `sql/online_shopping.sql` (selected 3NF). Do **not** treat `sql/campus_trade.sql` / `item` as the source of truth.

## Files owned by D

| File | Role |
|---|---|
| `web/product.php` | Single Product CRUD page, `?action=list\|add\|edit\|delete` |
| `web/includes/product_functions.php` | New data-access helpers only; C's `db_functions.php` is not modified |
| `web/css/product.css` | Module styles on top of C's `assets/auth.css` |
| `tests/product_http_test.py` | Isolated HTTP tests discovered by `tools/verify_member_c.py` |
| `docs/d-acceptance-and-integration.md` | This note |
| `docs/demo-ppt-D.md` | English demo outline with `[TBC]` placeholders |
| `docs/DBMS-Online-Shopping-Demo-D.pptx` | Draft deck generated from the outline; not a finished talk |

Untouched on purpose: C's install script, B's models/PDF, E's nine SQL files, A's report, `web/includes/db_functions.php`, `web/includes/auth_check.php` (legacy `home.php`/`admin.php` intercept stays until those pages are ported).

## Schema this module is aligned to

`product(product_id, seller_id, category_id, sku UNIQUE, title, description, specification, price>0, stock>=0, status IN (0,1), post_time)`

Related keys used by delete checks:

- `order_item(order_id, product_id)` — no `ON DELETE CASCADE` (historical lines must block a physical delete)
- `favorite(user_id, product_id)` and `cart(user_id, product_id)` — cascade exists, but the UI still refuses a delete while those rows remain so the operator sees an English reason instead of a raw SQL error

Browse helper: `v_product_browse` (read-only). Status `1` = listed, `0` = unlisted. There is no status `2` / Sold.

## Local acceptance

1. Import `sql/online_shopping.sql` into a **new** MySQL 8.0.31+ schema. Do not replay it over an existing database.
2. Copy `web/includes/db_config.local.example.php` to the ignored `db_config.local.php`, or set `DB_*` environment variables. Set `APP_ENV=demo` to use the public course accounts.
3. Sign in through C's `index.php` (`admin` / `admin123` or `user1` / `u1pass123`).
4. Open `web/product.php?action=list`.
5. Filter by title and category (`Apply filters`).
6. Add a product → English notice `Product created successfully.`
7. Edit it → `Product updated successfully.`
8. Delete an unreferenced product → `Product deleted successfully.`
9. Delete product `1` (seed Wireless Mouse, referenced by `order_item` / `favorite` / `cart`) → English block, no `SQLSTATE` / parent-row text.
10. `user1` cannot edit admin-owned rows (UI shows `Read only`; POST is rejected). `user1` can edit a product they just created. Admin can open `All statuses` and see unlisted rows (seed Skipping Rope).

Automated replay (owned instance, does not touch a shared MySQL):

```powershell
python tools/verify_member_c.py --mysqld "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe" --mysql "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" --php "D:\Program Files (x86)\XAMPP\php\php.exe" --instance-root C:\Temp\member-d-<unique>
```

`unittest discover` loads `tests/product_http_test.py` together with C's suite.

## Integration notes for the rest of the team

- Authentication contract is unchanged: `auth_check.php` exports `$currentUser` and `$conn`; mutations use `csrf_valid()`; output uses `escape_html()`.
- Landing page after login remains `account.php`. This PR does not add a nav link there (C-owned file). Demo URL is `product.php`.
- C's intercept of `home.php` / `admin.php` is left in place. Those files still speak the old `item` schema.
- Checkout, stock decrement and complaint ownership queries described in `docs/member-c/handoff.md` are **not** in this delivery.

## Honesty

PHP 8.5.12 (XAMPP) and MySQL 8.0.46 are present on this workstation. `tools/verify_member_c.py` on an owned instance (run `cad40d64a52d`) recorded **72 tests, 0 failures** in 814s, including all ten `product_http_test` cases. That run does not use a shared `online_shopping` schema. The PPT is a draft: it does not contain B's diagrams, E's nine query screenshots, or invented performance numbers.
