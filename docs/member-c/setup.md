# Member C setup and demonstration

## Requirements

- MySQL 8.0.16 or later; CHECK constraints must be enforced.
- PHP 8.1 or later with `mysqli` and `mysqlnd` (`get_result` support).
- A web browser. Bootstrap 5.3.3 CSS is included locally; no CDN connection is needed at runtime.
- Python 3 for the optional automated checks, and the MySQL client on PATH.

## Import the database

From the repository root, connect to a development MySQL instance and import:

```powershell
mysql -u root -p --default-character-set=utf8mb4 --execute="source sql/online_shopping.sql"
```

The script creates `online_shopping`, eleven tables, explicit ALTER TABLE constraints, seven reporting/browsing indexes, two views and fictional seed data. It never drops existing data. Use a new, empty database; a second import stops on the first existing table. Do not use `--force`. If an interrupted import leaves partial tables, inspect it and use a fresh development instance rather than replaying the script over customer data. `campus_trade` is not changed.

All core tables have at least ten rows. In MySQL, confirm:

```sql
USE online_shopping;
SHOW TABLES;
SELECT * FROM v_order_summary ORDER BY order_id;
```

## Configure PHP

Copy `web/includes/db_config.local.example.php` to `web/includes/db_config.local.php` and edit the connection details. The local file is ignored by Git. Alternatively, set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` and `DB_PASSWORD` in the PHP process environment. Environment values take precedence over the local file. Defaults are `127.0.0.1`, port `3306`, database `online_shopping`, user `root`, empty password for local development.

Start from the repository root:

```powershell
New-Item -ItemType Directory -Force .local/sessions | Out-Null
php -d session.save_path=.local/sessions -S 127.0.0.1:8088 -t web
```

Open [the local entry page](http://127.0.0.1:8088/index.php). Use a dedicated session storage directory, as shown, so another application with a shorter garbage-collection lifetime cannot purge these sessions. The application sets its storage retention to at least thirty minutes. Configure the corresponding session.save_path when using Apache or another PHP SAPI. PHP's built-in server is suitable for this local demonstration. Use an HTTPS-capable server for deployment, configure PHP not to display internal errors, and use database credentials appropriate to that environment. Password fields are masked in the browser, passwords are hashed on the server with PHP `password_hash`, and HTTPS protects the transport. A browser-side hash is not a substitute for HTTPS or server-side password hashing.

If `php` is not on PATH, use its absolute executable path. On this prepared workstation only, the portable PHP runtime is at `.local/php/php.exe`. It is a downloaded test dependency and is excluded from Git and the handoff package. Its CLI command needs `-d extension_dir=.local/php/ext -d extension=mysqli` if no php.ini enables mysqli. Windows MySQL may not accept a Chinese data-directory path; the validation instance uses a separate English temporary directory, while all source files stay here.

## Seed accounts

| Username | Password | Role | Expected outcome |
| --- | --- | --- | --- |
| `admin` | `admin123` | Administrator | Account page with administrator badge |
| `user1` through `user10` | `u1pass123` | Customer | Account page with customer badge |
| `frozen` | `Frozen123!` | Frozen customer | Login rejected |

These are public fictional demo credentials, not production secrets. Successful registration always creates an active customer, even if forged POST fields request an administrator role. Email is optional and stored as NULL when blank. Usernames and non-null emails are unique under the database's case-insensitive collation.

## Demonstration sequence

1. Open `account.php` without logging in; observe the login redirect.
2. Select **Create account**, enter a new username, matching password and phone, then submit. The success message asks the user to sign in.
3. Sign in with that account; verify the username, role and profile fields.
4. Sign out from the header; confirm a fresh visit to `account.php` requires login.
5. Sign in as `admin` and show the administrator badge; then try the frozen account and observe rejection.

The old `home.php` and `admin.php` links temporarily redirect authenticated users to `account.php`. D must port their Product queries and remove the marked transitional block in `auth_check.php` before those pages become the integrated shopping application.

## Asset provenance

Bootstrap 5.3.3 CSS was downloaded from the npm release via jsDelivr and is redistributed with `web/assets/bootstrap.LICENSE` (MIT). The custom artwork uses CSS shapes. PHP's official password API documentation is available at [password_hash](https://www.php.net/manual/en/function.password-hash.php). The test runtime was obtained from the [official PHP Windows downloads](https://www.php.net/downloads.php?os=windows&version=8.4).
