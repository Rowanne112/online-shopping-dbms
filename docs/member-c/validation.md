# Member C validation record

Validation date: 2026-12-03 (Asia/Shanghai). Runtime: PHP 8.4.28, MySQL Community Server 8.0.46, Python 3.13 on Windows. The schema supports MySQL 8.0.16+; the application's minimum PHP version is 8.1. These lower version floors were not separately executed.

## Database checks

The SQL script imported successfully into a new isolated instance listening only on `127.0.0.1:3307`. The data directory was `C:/Temp/online-shopping-member-c-20261203/mysql`, separate from existing user databases. Importing into the working production database was not part of validation. The official PHP test runtime's SHA256 was `c1f9280588b7b6ad7b518969022f0b0175f106fab9d0639ad0e4ce7cd47ac1ed`.

| Table | Seed rows |
| --- | ---: |
| user | 12 |
| category | 10 |
| product | 12 |
| address | 11 |
| order | 12 |
| order_item | 24 |
| payment | 12 |
| favorite | 12 |
| cart | 12 |
| complaint | 10 |
| notice | 10 |

Nine database test methods passed. They check eleven entities and minimum row counts, order 1's two lines and total CNY 149.80, payment totals, invalid address ownership, missing foreign keys, negative price/stock, zero quantities, invalid user status, duplicate payments/order lines, division/self/outer-join seed coverage historical-product deletion restrictions, database selection and valid product/order chronology. A repeated import stopped at the existing user table and preserved all eleven row counts; see database-results.txt.

## User module checks

Fifteen real HTTP test methods passed. They check hashed password storage, registration with a forged admin role, duplicate usernames and emails, invalid registration fields, malformed array-shaped fields, missing/wrong CSRF tokens, wrong passwords, frozen accounts, injection attempts, protected-route redirects, customer/admin displays, session rotation, no-store caching, role changes, freezing an active session, logout replay and thirty-minute idle expiration. Regression coverage also checks mixed-case Windows legacy routes, logout during a database outage and session storage retention throughout the idle window. A simulated missing-table condition verifies a generic English 503 response without a SQL statement or fatal-error details.

The full suite contained **24 passing tests with no failures or skips**. The final run freshly imported the revised SQL into `online_shopping_c_verification` (only the database identifier was substituted), used a second PHP process on port 8089 and selected that schema through DB_NAME. It completed in 24.700 seconds; the raw test record is in final-test-results.txt. PHP lint passed for every PHP file, including the preserved historical scaffold. JavaScript syntax checking passed for `web/assets/auth.js`.

## Reproduce the automated checks

Run only against a disposable seeded database. The HTTP suite creates unique `auth_test_` users and deletes those accounts afterward; one test temporarily renames the user table and restores it in a finally block. Another test creates and drops a uniquely named auth_db_probe_ database to verify DB_NAME selection; this requires CREATE/DROP DATABASE privileges on the isolated test server. Do not run it while others are using the same database. No mock database or mock HTTP server is used.

Start PHP from the repository root after configuring the same test database. Use a dedicated session directory to enable the timeout fixture:

```powershell
New-Item -ItemType Directory -Force .local/sessions | Out-Null
$env:DB_PORT = '3307'
php -d session.save_path=.local/sessions -S 127.0.0.1:8088 -t web
```

In a second terminal, with `mysql` on PATH:

```powershell
$env:DB_PORT = '3307'
$env:APP_URL = 'http://127.0.0.1:8088'
$env:PHP_SESSION_DIR = (Resolve-Path .local/sessions).Path
$env:PHP_BIN = (Get-Command php).Source
python -m unittest discover -s tests -p '*_test.py' -v
Get-ChildItem web -Filter *.php -Recurse | ForEach-Object { php -l $_.FullName }
node --check web/assets/auth.js
```

`MYSQL_BIN` selects a MySQL client executable if needed. The test client reads `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` and `MYSQL_PWD`; PHP reads `DB_PASSWORD`. Set the matching password variables locally if the test instance requires one. Neither test reads the ignored PHP local configuration file, so set matching environment values in both terminals. `PHP_SESSION_DIR` must match the PHP server's session.save_path. Without it, the idle-expiration and retention tests are explicitly skipped. PHP_BIN selects the PHP CLI for the retention test. The mixed-case route test runs on Windows and is skipped on case-sensitive platforms.

## Browser evidence

The desktop sign-in, registration, account and logout-confirmation pages were visually inspected and captured. The mobile sign-in and registration forms were inspected using a narrow viewport override, which was reset afterward. The mobile DOM reported equal content and viewport widths (375 CSS pixels), with no horizontal overflow. Screenshots are real browser output, stored in `screenshots/01-sign-in.jpg` through `06-mobile-register.jpg`.

## Integration limits

The tested flow is Member C's user module. Product CRUD, checkout/inventory transactions, native model source files and E's nine-query demo are separate deliverables. The original home/admin product implementation is protected by a temporary redirect until D ports it. The server-side hashes replace the legacy MD5 approach; existing campus_trade accounts are not migrated. The script creates a new database and supplies fictional accounts.
