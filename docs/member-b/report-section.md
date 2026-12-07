# Online Shopping Database Design: selected 3NF contract

Member B selected this design on 2026-12-07. Product is the CRUD entity. C must integrate this 64-column target into the shared SQL before the running application can be described as using it.

## Scope and entities

| Entity | Primary key | Responsibility |
| --- | --- | --- |
| user | user_id | Customers and administrators with account credentials and status. |
| category | category_id | A product taxonomy with optional parent categories. |
| product | product_id | Catalog entries, seller, category, SKU, current price and available stock. |
| address | address_id | Immutable buyer-owned shipping destinations; edits insert a replacement row. |
| order | order_id | Order headers, shipping address, state and creation time; buyer derived through Address. |
| order_item | order_item_id | The Order–Product association with quantity and historical sale price. |
| payment | payment_id | At most one simulated payment record for each order. |
| favorite | user_id, product_id | The User–Product association for saved products. |
| cart | user_id, product_id | The User–Product association for cart lines and quantities. |
| complaint | complaint_id | A buyer complaint about a particular order line and its handling state. |
| notice | notice_id | Announcements published by an existing user; the application checks the administrator role. |

The target has 11 tables, 64 columns, 14 FKs, 11 PKs, 7 additional UNIQUE constraints, 12 CHECK expressions, 7 explicit workload indexes, 2 views and 1 trigger.

## Logical design

The [selected LDM overview](diagrams/3nf-ldm-01.png), detail views and [four cardinality examples](diagrams/3nf-ldm-04.png) accompany the editable source. The selected LDM has 14 resolved links and one explicitly non-generating N:N summary.

| Parent -> child | Participation | FK |
| --- | --- | --- |
| category → category | 0..N children; 0..1 parent | fk_category_parent |
| user → product | 0..N children; 1 parent | fk_product_seller |
| category → product | 0..N children; 1 parent | fk_product_category |
| user → address | 0..N children; 1 parent | fk_address_user |
| order → order_item | 0..N children; 1 parent | fk_order_item_order |
| product → order_item | 0..N children; 1 parent | fk_order_item_product |
| order → payment | 0..1 children; 1 parent | fk_payment_order |
| user → favorite | 0..N children; 1 parent | fk_favorite_user |
| product → favorite | 0..N children; 1 parent | fk_favorite_product |
| user → cart | 0..N children; 1 parent | fk_cart_user |
| product → cart | 0..N children; 1 parent | fk_cart_product |
| user → notice | 0..N children; 1 parent | fk_notice_publisher |
| address → order | 0..N children; 1 parent | fk_order_address |
| order_item → complaint | 0..N children; 1 parent | fk_complaint_order_item |

Order-Payment is 1:0..1, User-Address is 1:N, Order-Address is N:1 and Order-Product is N:N through Order Item. Empty headers may exist during checkout assembly; completing checkout requires at least one line.

## Physical design

The [selected PDM](diagrams/3nf-pdm-01.png) uses InnoDB, utf8mb4, short generated integer keys, composite Cart/Favorite keys, DECIMAL for money and mandatory/optional values matching the selected dictionary. The installed MySQL 5.0 PowerDesigner definition is a template label; the actual project contract is Oracle MySQL 8.0.31+. Use the review DDL and C-integrated script, not an unchecked export from the older template.

## Normalization

Member B selected the optimized 3NF design on 2026-12-07. Its eleven relations contain 64 columns, 14 FKs and seven additional UNIQUE constraints. The current shared SQL is retained as a 67-column reference until Member C integrates the selected contract; it is not represented as already migrated.

In the earlier Order relation, order_id is a candidate key and address_id determines buyer_id under the buyer-owned-address rule. The dependency order_id -> address_id -> buyer_id is transitive. A composite ownership FK checks consistency but does not remove this non-key dependency. The selected Order therefore stores address_id and derives its buyer through Address.

In the earlier Complaint relation, order_item_id determines order_id and the order determines its buyer, the only allowed complainant. Multiple complaints may concern one line. The selected Complaint stores order_item_id and removes order_id and complainant_id; its ownership path is Complaint -> Order Item -> Order -> Address -> User.

Every retained mandatory FK path reaches exactly one parent, so joining those parent relations reconstructs the three removed values without multiplying rows. The fixture reconstruction found no mismatches across the 137 source rows. Three redundant composite superkeys used solely by the old FKs are removed; the business UNIQUE keys on Order Item and Payment remain.

Under the documented identifier/business dependencies, the remaining nine relations separate their subjects. Order Item.unit_price is a historical checkout price, not the current Product price; Payment.amount records a payment event. The order total is derived from lines. Nullable UNIQUE email and transaction_ref are not assumed to be relational candidate keys.

The selected design enforces immutable Address values and ownership with trg_address_immutable, a BEFORE UPDATE trigger. All address edits insert a replacement row; no-op updates succeed and FKs restrict deletion of referenced rows. This protects historical buyers/shipping details without a concurrent order-existence read. Gift shipping or an independently owned delivery address requires a revised model. Request-level authorization still belongs in the application.

## Indexes and integrity

| Index | Columns | Reason |
| --- | --- | --- |
| idx_product_category_status_price | category_id, status, price | Category and listing filters, followed by a price range or price ordering. |
| idx_product_status_time | status, post_time | Listed-product browsing ordered by publication time. |
| idx_product_title | title | Title equality or a left-anchored prefix search; not a leading-wildcard search. |
| idx_order_status_time | status, order_time | Order reports filtered by state and time. |
| idx_payment_status_time | status, paid_time | Successful/pending payment reports and payment-date filters. |
| idx_notice_time | publish_time | Recent-announcement lists. |
| idx_order_address_time | address_id, order_time | Order history for selected addresses; join Address to derive the buyer. |

Address.user_id uses its FK-supporting index; idx_address_user is not separately declared. Customer history joins Address and may require sorting across several addresses. v_order_summary retains derived buyer_id and line-derived totals. Twelve named CHECK expressions are grouped as equivalent checks on seven native PDM tables.

## Validation and team handoff

All four native files were saved/reopened in PowerDesigner 16.7.1.6488. The audit checks the 67-column reference against the current SQL and the 64-column selected pair against its documented transformation, including types, nullability, defaults, identities, keys, exact joins/actions, cardinalities, CHECKs, indexes, views and trigger text. Native hashes reject stale records. PNG/EMF files are native exports; only outer PNG whitespace is trimmed.

An isolated MySQL 8.0.46 run preserved 137 source rows and passed 24 checks. Eight execution plans were captured; a ten-row Notice scan is an observed choice, not an error or a production benchmark. The identity-verified owned server was normally shut down and its port closure checked.

C uses [the integration checklist](C-integration.md); D/E implement against this selected ownership contract; A uses this report and selected figures. The old shared SQL remains unchanged in this B PR until C follows up. See [research and primary sources](research.md), [model audit](evidence/model-audit.json) and [live checks](evidence/optimization/validation.json).
