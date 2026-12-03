# Member C database and user management deliverables

Member C implements rubric 2.3 (MySQL scripts, 10 points) and 3.1 (user management, 10 points) for the Online Shopping Platform. The implementation extends the team's existing campus-trade scaffold and provides eleven related entities, sample data and an English registration, login and logout flow.

| Deliverable | Location |
| --- | --- |
| Database, constraints, indexes, views and seed data | `sql/online_shopping.sql` |
| English user module | `web/index.php`, `web/account.php`, `web/logout.php`, shared includes and `web/assets/` |
| Installation and demo accounts | [Setup](setup.md) |
| Tables, fields, keys and cardinalities for B | [Schema dictionary](schema.md) |
| Integration contracts for D and E | [Handoff](handoff.md) |
| English text for A's report | [Report section](report-section.md) |
| Reproduction commands and verified results | [Validation](validation.md), [test output](final-test-results.txt), [database output](database-results.txt) |
| Independent review and corrections | [Review record](review.md), [full source checks](source-checks.txt) |
| UI and MySQL screenshot evidence | [Screenshot index](screenshots/README.md) |
| Normalization exceptions and team decision | [Functional dependencies](normalization.md) |
| Change list, readiness and team actions | [PR summary](PR.md), [acceptance checklist](acceptance.md) |

The Member C flow passed the final 54-test and browser checks. The strict-3NF team decision remains open, as documented below. Product CRUD, the nine-query demonstration, LDM/PDM source models, the combined report and the presentation remain with their assigned owners. `sql/campus_trade.sql`, `web/home.php`, `web/admin.php`, `web/style.css` and `web/includes/db_functions.php` are the team's historical reference files. They do not define the new schema or the final Product implementation.

The repository's root README still describes that historical scaffold. Use this directory for Member C setup and integration instructions. The new database is `online_shopping`; importing `campus_trade.sql` is unnecessary.
