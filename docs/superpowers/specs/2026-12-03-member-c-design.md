# Member C: database and user management

Implement the Member C work defined in the task wall and local assignment. The user selected direct completion on 2026-12-03 and delegated implementation details.

## Approach and scope

Extend the existing PHP/mysqli/MySQL scaffold. A full application rewrite would duplicate D's Product CRUD work. Keeping the eight-table campus-trade schema would fail the assignment. The selected approach adds an eleven-table online-shopping schema and a complete standalone authentication flow, with a stable handoff for B, D and E.

Deliver English SQL comments, seed data, user interfaces, setup instructions, schema dictionary and a report section. Preserve the historical SQL and D's legacy product pages/functions for reference; the new authentication entry point lands on account.php rather than invoking those unfinished pages. Do not implement D's CRUD or E's nine queries. Do not push main or change the task wall.

## Database

MySQL 8.0.31+; InnoDB; utf8mb4. Database online_shopping, tables user, category, product, address, order, order_item, payment, favorite, cart, complaint and notice. Use explicit CREATE TABLE, ALTER TABLE and CREATE INDEX. Monetary values use DECIMAL. All tables have primary keys, appropriate foreign keys and checks. Import is non-destructive and fails on existing tables; never silently reset data.

category.parent_id supports a self join. user-address is 1:N; order-user is N:1; order-product is N:N through order_item; order-payment is 1:0..1, with one pending/success/failed payment record per seeded order. order references an address owned by its buyer through a composite FK. Product has stock, specification, description, SKU and seller. Order lines retain unit_price as a historical snapshot. Order total is derived in a view. Payments are simulated; no real gateway. At least ten rows per table, mixed order/payment states, users with/without orders, empty categories, multi-line orders and a buyer covering all products in one category support E's work.

## Authentication

PHP 8.1+ with mysqli/mysqlnd. Keep user_id, username, role, status, password and register_time names. password is VARCHAR(255), contains password_hash output, checked by password_verify. Registration always creates active ordinary users and validates username, password (at least 8 Unicode code points and at most 72 UTF-8 bytes), matching confirmation, phone and optional email. Use prepared statements, CSRF tokens, escaped HTML, generic database errors, secure cookie settings, login session rotation, 30-minute idle timeout and current-user status/role lookup on protected requests. Logout uses POST with CSRF, clears state/cookie and rejects session replay. GET logout provides confirmation for legacy links. Invalid input shapes return English validation errors. HTTPS is required for deployments; password masking/client hashing cannot replace HTTPS or server-side password hashing.

The protected account page provides an English session/role display and logout. Legacy home/admin routes redirect to this page until D ports them; this avoids exposing broken campus-trade queries. D can remove that transitional routing after integration. The shared auth guard remains reusable.

## Validation and deliverables

Use an isolated MySQL data directory on loopback, not existing databases. Test real SQL imports, counts, relationship integrity, rejected invalid writes and representative query data. Test real HTTP registration/login/logout, duplicate users, bad credentials, SQL injection, CSRF, role escalation, frozen accounts, timeouts and old-cookie replay. Check all PHP syntax; inspect desktop/mobile UI. Include reproducible tests and factual validation results. Provide a clean zip and local branch lizewen for review; remote publishing remains separate from local completion.

The final audit request supersedes earlier defaults: require explicit database credentials, explicit APP_ENV=demo for public seed hashes, cross-session login throttling, and owned-instance test manifests. See the audit implementation plan and docs/member-c/normalization.md.
