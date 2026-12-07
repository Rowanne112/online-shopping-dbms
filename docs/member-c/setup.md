# Member C setup and demonstration

## Supported environment

Use **MySQL 8.0.31 or later** throughout the team, PHP 8.1+ with mysqli/mysqlnd, and a browser. MySQL 8.0.31 is the common floor for enforced CHECK constraints and native UNION, INTERSECT and EXCEPT fixture checks. This delivery is actually verified on MySQL 8.0.46 and PHP 8.4.28; the minimum versions are not separately certified. Bootstrap 5.3.3 and its MIT license are bundled locally.

## Database installation

From the repository root, use a schema-administration connection with DDL/TRIGGER privileges on a new development instance:

```powershell
mysql -u YOUR_SCHEMA_ADMIN -p --default-character-set=utf8mb4 --execute="source sql/online_shopping.sql"
```

If binary logging is enabled and log_bin_trust_function_creators=0, a schema account with only database-level DDL/TRIGGER privileges may still encounter error 1419 when creating the trigger. Have an appropriately privileged DBA perform installation; do not grant SUPER to the Web application account or change global trust settings as part of the quickstart. See [MySQL stored-program binary logging](https://dev.mysql.com/doc/refman/8.0/en/stored-programs-logging.html). Inspect partial DDL state after an error before retrying.

The script creates `online_shopping` and eleven tables. CREATE TABLE defines the columns first. ALTER TABLE then adds all eleven primary keys, enables the nine AUTO_INCREMENT identifiers after their supporting keys exist, and adds unique keys, foreign keys and checks. Seven explicit workload indexes, two read views and trg_address_immutable follow. The script implements B's selected 3NF design: 64 columns, 14 FKs, seven additional UNIQUE constraints and twelve CHECKs. Order and Complaint ownership is derived through Address/Order Item. All 137 fixtures remain. This is a fresh-install script, not an ALTER migration for an existing database; back up and coordinate any retained-data migration before enabling writes.

The script is for a new, empty database and stops at an existing table. Do not use `--force` or replay it over existing data. DDL implicitly commits in MySQL, so an interrupted import may leave partial tables; inspect that state rather than assuming the whole script rolls back. `campus_trade.sql` is historical reference and is not a prerequisite.

The included records and public accounts are **course demonstration data only**. Do not import them into a deployed service. Table row counts are recorded in validation.md. The selected model and ownership/authorization boundary are documented in normalization.md. Address edits insert a new row, even when the old address is unused; byte-identical no-op updates are allowed. The approved binary-comparison correction and B synchronization item are recorded in trigger-correction.md.

## Configure the web database connection

Copy `web/includes/db_config.local.example.php` to the ignored `db_config.local.php` and replace both credential placeholders with your local application account. Alternatively set DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD in the PHP process environment. Environment variables take precedence. There is no implicit root/empty-password login. Missing configuration returns a generic English 503 response.

Use a dedicated application account with SELECT, INSERT, UPDATE and DELETE on this project's schema; schema installation and test DDL use a separate administration connection. Production mode rejects root or an empty database password. PHP enables strict SQL mode, utf8mb4, and mysqli exception handling. The host, port and database name have local defaults, but the application username must be supplied explicitly.

To enable the supplied course accounts locally, set APP_ENV to exactly `demo`. Every other value, including an unset variable, selects production behavior. Production behavior rejects the known public demonstration passwords for their seeded usernames, even when the same password has been rehashed with another salt. Protected pages recheck that policy as well as current role/status. Production also rejects sessions originally issued in demo mode or by pre-upgrade code without the new origin markers; password rotation does not rehabilitate such sessions. Set a genuinely different password out of band before using such an account in deployment; removing demo data and provisioning real accounts is preferable. New ordinary registrations remain usable in production mode.

## Start the local demonstration

After configuring credentials:

```powershell
$env:APP_ENV = 'demo'
New-Item -ItemType Directory -Force .local/sessions | Out-Null
$env:LOGIN_RATE_LIMIT_DIR = Join-Path (Get-Location) '.local/login-rate-limit'
php -d session.save_path=.local/sessions -d display_errors=0 -S 127.0.0.1:8088 -t web
```

Open http://127.0.0.1:8088/index.php. If PHP is not on PATH, use its full executable path. On the prepared workstation, `.local/php/php.exe` is a verified portable test dependency; it is excluded from the delivery package. If its ini file does not load mysqli, add `-d extension_dir=.local/php/ext -d extension=mysqli`.

Keep session and rate-limit storage private to this application and outside the `web` document root. Give the PHP service account write access. Session storage retention is at least thirty minutes; another application's garbage collector must not share the directory. Configure the same session.save_path and environment settings in Apache or another SAPI. The built-in server is only for local demonstration. Use HTTPS, a dedicated database account and disabled display_errors for deployment. A client-side hash does not replace HTTPS or server-side password hashing.

## Input and session behavior

Usernames contain 3-32 ASCII letters, digits or underscores. Passwords contain at least eight Unicode code points and at most 72 UTF-8 bytes, with no null character; whitespace is preserved. JavaScript and PHP apply the same character/byte rules. Password confirmation must match exactly. Phone numbers contain 7-15 digits, may have one leading +, must start with a nonzero digit, and contain no spaces or separators. This is a format check, not proof of phone ownership. Email is optional; blank email becomes NULL.

The module uses prepared statements, escaped output, CSRF tokens, cookie-only HttpOnly/SameSite sessions, login session rotation, current role/status checks and a thirty-minute idle limit. Secure cookies are enabled under HTTPS. Logout GET/HEAD shows confirmation; POST with a valid CSRF token destroys the local session independently of MySQL availability. Other methods return 405 and do not sign the user out. Invalid tokens and malformed actions produce English errors.

Failed sign-ins are limited across cookie jars: at most five failed/in-flight checks for one client-IP/username pair and twenty across usernames for one client IP in a fifteen-minute fixed window. Username keys are case-insensitive. A successful login clears that username's failure counter; it does not clear unrelated IP failures. A blocked request returns 429 with Retry-After. Each in-flight check has a window-bound ticket. Confirmed failures and pending checks are separate; state is committed by synced atomic replacement under a stable separate lock. The limiter uses file locking, trusts REMOTE_ADDR rather than arbitrary forwarded headers, and fails with 503 if its state is corrupt or unavailable. It targets this single-host course app; a multi-host deployment would need a shared limiter. Preserve private OS permissions and remove expired files only during stopped-service maintenance; do not delete a live lock file.

## Public seed credentials

| Username | Password | Role/state |
| --- | --- | --- |
| admin | admin123 | Administrator, demo mode only |
| user1 through user10 | u1pass123 | Customer, demo mode only |
| frozen | Frozen123! | Frozen; login rejected |

Demo credentials are not displayed on the public login page. Registration always creates an active ordinary customer and ignores forged role/status fields.

## Integration and provenance

The user entry point is index.php and its protected landing page is account.php. The existing home.php/admin.php files still contain historical item/order queries. Their executing-file paths are temporarily intercepted in auth_check.php, including Windows capitalization variants, until D adapts the Product module. The precise removal checklist is in handoff.md.

Bootstrap 5.3.3 is redistributed with bootstrap.LICENSE. The password API is documented by [PHP](https://www.php.net/manual/en/function.password-hash.php); native set operations are documented by [MySQL](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html). The portable test runtime came from the official PHP Windows release and is not an application dependency artifact.
