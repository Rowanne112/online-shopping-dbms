# Online Shopping Platform · DBMS Course Project

Shenzhen University database systems course project. Member C's UI, current schema comments and report materials are in English. Product is the team's CRUD entity.

## Current implementation

Member C's database and user module were integrated through [PR #1](https://github.com/Rowanne112/online-shopping-dbms/pull/1). The current database script is **[sql/online_shopping.sql](sql/online_shopping.sql)** and the database name is `online_shopping`.

- Eleven tables: User, Category, Product, Address, Order, Order Item, Payment, Favorite, Cart, Complaint and Notice.
- Primary keys added with `ALTER TABLE`, followed by `AUTO_INCREMENT`, unique/foreign keys and domain constraints; seven explicit non-key indexes and two views.
- At least ten fictional rows per table, 137 seed rows in total, with fixture coverage for the nine query categories.
- English registration, sign-in, protected account page and CSRF-protected sign-out; prepared statements, password hashing, session controls and cross-session login throttling.

The complete shopping application is still being integrated. `home.php`, `admin.php` and `includes/db_functions.php` retain the historical campus-trade implementation. Their entry routes are temporarily redirected by `auth_check.php` until D adapts their SQL and UI. See the [integration handoff](docs/member-c/handoff.md) before removing that marked block; keep the authentication checks.

## Requirements

| Component | Requirement |
| --- | --- |
| Database | MySQL **8.0.31+**, InnoDB and utf8mb4; native `INTERSECT`/`EXCEPT` are used by fixture checks |
| Backend | PHP **8.1+** with mysqli/mysqlnd |
| Frontend | HTML, CSS, JavaScript and locally bundled Bootstrap 5.3.3 |
| Test runner | Python **3.9+**, plus local MySQL server/client and PHP executables |

Actual acceptance used MySQL 8.0.46, PHP 8.4.28 and Python 3.13. The minimum versions were not separately executed. Bootstrap's [MIT license](web/assets/bootstrap.LICENSE) is included.

## Local setup

Run these commands from the repository root. Detailed environment and integration instructions are in [Member C setup](docs/member-c/setup.md).

### 1. Import the current schema

Use a schema-administration connection on a new development database:

```powershell
mysql -u YOUR_SCHEMA_ADMIN -p --default-character-set=utf8mb4 --execute="source sql/online_shopping.sql"
```

The script creates `online_shopping`. It stops at an existing table; do not use `--force` or replay it over an existing installation. MySQL DDL implicitly commits, so inspect partial state after an interrupted import. `sql/campus_trade.sql` is historical reference and must not be imported for this setup.

### 2. Supply explicit application credentials

Create a dedicated MySQL application account with `SELECT`, `INSERT`, `UPDATE` and `DELETE` privileges on `online_shopping.*`, then copy the configuration example:

```powershell
Copy-Item web/includes/db_config.local.example.php web/includes/db_config.local.php
```

Edit the ignored `db_config.local.php` with that account's real local credentials. The example's username/password are placeholders. Do not edit or commit credentials in the shared `db_config.php`. Alternatively set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` and `DB_PASSWORD` in the PHP process environment; environment variables take precedence.

There is no implicit root/empty-password connection. Missing configuration returns a generic 503 response. Production mode also rejects root or an empty database password.

### 3. Start the local course demonstration

```powershell
$env:APP_ENV = 'demo'
New-Item -ItemType Directory -Force .local/sessions | Out-Null
$env:LOGIN_RATE_LIMIT_DIR = Join-Path (Get-Location) '.local/login-rate-limit'
php -d session.save_path=.local/sessions -d display_errors=0 -S 127.0.0.1:8088 -t web
```

Open **http://127.0.0.1:8088/index.php**. Successful sign-in opens `account.php`. Configure the same credentials, mode and private storage when using Apache/phpStudy or another PHP SAPI. PHP's built-in server is for local demonstration only.

Public fictional course accounts require `APP_ENV` to be exactly `demo`:

| Username | Password | State |
| --- | --- | --- |
| `admin` | `admin123` | Active administrator |
| `user1` through `user10` | `u1pass123` | Active customers |
| `frozen` | `Frozen123!` | Frozen; sign-in rejected |

Any other or unset `APP_ENV` uses production behavior, which blocks known public demo passwords and demo-origin sessions. New ordinary registrations work in production mode with proper database credentials. The seed data and public accounts are for coursework, not deployment; keep sessions and rate-limit files outside the web root and use HTTPS for deployment.

## Verification and evidence

The original 24-test baseline and the expanded **54-test suite** passed on isolated real MySQL/PHP instances, with no skips. The 54-test suite was also rerun successfully before merging PR #1. Desktop/mobile browser checks covered registration, new-account sign-in and access interception after sign-out.

- [Acceptance checklist](docs/member-c/acceptance.md), [raw test output](docs/member-c/final-test-results.txt) and [reproduction/safety details](docs/member-c/validation.md).
- [Screenshot index](docs/member-c/screenshots/README.md) and [recorded MySQL evidence](docs/member-c/evidence/mysql-identity-and-counts.txt). MySQL screenshots transparently display genuine recorded CLI output in a browser.
- `tools/verify_member_c.py` creates a **new owned MySQL instance** and disposable schema before running mutating tests. Use the documented runner with a new instance directory and free nondefault ports; do not point the tests at a shared database or run them directly against the team installation.

## Modeling and team integration

Order–Payment is **1:0..1**: every payment belongs to one order, while an order may have no payment row. All seed orders currently have one payment row. The integrated checkout workflow should create the order header, lines and a pending payment in one transaction.

Order and Complaint retain redundant ownership/reference fields for the team contract and are **not strictly in 3NF** under the documented dependencies. Composite foreign keys enforce consistency but do not remove those dependencies. B, D and E must agree on the exceptions or a coordinated decomposition before claiming that all physical tables satisfy 3NF. See the [normalization analysis](docs/member-c/normalization.md) and [schema dictionary](docs/member-c/schema.md).

| Member | Assigned work / next integration step |
| --- | --- |
| A | Requirements and combined English report; reuse the [Member C report materials](docs/member-c/report-section.md) |
| B | Final LDM/PDM aligned with the current SQL, cardinalities and normalization decision |
| C | Database and user module; [deliverables and handoff](docs/member-c/README.md) |
| D / group leader | Product CRUD, legacy-page adaptation, demonstration and final team integration |
| E | Nine query implementations, explanations and demonstration; C's fixture probes are supporting checks |

The historical [reuse guide](docs/reuse-guide.md) describes the original scaffold and migration tasks; it is not the current installation guide. Model files, Product CRUD, the query demonstration and the combined report/presentation remain with their assigned owners.

## Repository layout

```text
sql/online_shopping.sql              Current eleven-table schema and seed data
sql/campus_trade.sql                 Historical reference only
web/index.php                        English registration and sign-in
web/account.php                      Protected account landing page
web/logout.php                       Sign-out confirmation and POST action
web/includes/                        Shared DB, auth, session and rate-limit helpers
web/assets/                          Current user UI and bundled Bootstrap
web/home.php, web/admin.php           Historical pages awaiting D's integration
web/includes/db_functions.php        Historical data-access code for D to adapt
tests/                               Database, HTTP, input, concurrency and safety checks
tools/                               Isolated runner, evidence export and C packaging
docs/member-c/                       Setup, schema, report materials, evidence and handoff
CONTRIBUTING.md                      Team branch and PR rules
```

Read [CONTRIBUTING.md](CONTRIBUTING.md) before contributing. Work on a personal/topic branch, keep changes within the agreed scope and merge through a PR. Do not push directly to `main` or commit private configuration/runtime files. The group leader coordinates shared-file updates and the final combined submission.
