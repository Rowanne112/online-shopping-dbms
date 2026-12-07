# Online shopping schema dictionary

`sql/online_shopping.sql` implements B's selected 3NF contract for D/E. Inventory: 11 tables, 64 columns, 14 FKs, 11 PKs, 7 additional UNIQUE constraints, 12 CHECKs, 7 explicit workload indexes, 2 views and 1 trigger. Identifiers are lowercase; the conceptual Product entity maps to `product`. Quote the reserved table name as `` `order` `` in every query. All tables use InnoDB and `utf8mb4_unicode_ci`. Monetary values are CNY; dates use the project's local demonstration timeline.

## Tables and fields

PK means primary key, FK means foreign key and UQ means unique key. `INT` identifiers are signed auto-increment integers unless they are part of the cart/favorite composite key. Required fields are NOT NULL unless marked nullable. The SQL file is authoritative for complete types, defaults and constraint names.

| Table | Primary key | Fields and relationships |
| --- | --- | --- |
| `user` | `user_id` | `username VARCHAR(32)` UQ; `password VARCHAR(255)` PHP hash; `role ENUM(user,admin)` default user; `phone VARCHAR(20)`; nullable `email VARCHAR(254)` UQ; `status TINYINT` 0/1; `register_time DATETIME` default current timestamp |
| `category` | `category_id` | nullable `parent_id` FK to category; `name VARCHAR(64)` UQ |
| `product` | `product_id` | `seller_id` FK user; `category_id` FK category; `sku VARCHAR(40)` UQ; `title VARCHAR(128)`; `description TEXT`; `specification VARCHAR(255)`; `price DECIMAL(10,2)>0`; `stock INT>=0`; `status TINYINT` 0/1; `post_time DATETIME` |
| `address` | `address_id` | `user_id` FK user; `recipient VARCHAR(64)`; `phone VARCHAR(20)`; `region VARCHAR(128)`; `street VARCHAR(255)`; `postal_code VARCHAR(16)`; all values immutable on UPDATE |
| `` `order` `` | `order_id` | `address_id` FK address; buyer derived from Address.user_id; `status TINYINT` 0 pending, 1 paid, 2 completed, 3 cancelled; `order_time DATETIME` |
| `order_item` | `order_item_id` | `order_id` FK order; `product_id` FK product; `quantity INT` 1..9999; `unit_price DECIMAL(10,2)>0` historical snapshot; UQ `(order_id,product_id)` |
| `payment` | `payment_id` | `order_id` FK order and UQ; `amount DECIMAL(12,2)>0`; `method ENUM(alipay,wechat,card)`; `status ENUM(pending,success,failed)`; nullable UQ `transaction_ref VARCHAR(64)`; nullable `paid_time DATETIME` |
| `favorite` | `(user_id,product_id)` | FK user and product; `fav_time DATETIME`; cascades when an unreferenced user/product is deleted |
| `cart` | `(user_id,product_id)` | FK user and product; `quantity INT` 1..9999; `add_time DATETIME`; same cascade behavior |
| `complaint` | `complaint_id` | `order_item_id` FK order_item; order/author derived through the line, order and address; `category ENUM(not_as_described,not_delivered,damaged,other)`; `reason VARCHAR(255)`; nullable `handle_advice VARCHAR(255)` and `handle_time DATETIME`; `status TINYINT` 0/1 |
| `notice` | `notice_id` | `publisher_id` FK user; `title VARCHAR(128)`; `content TEXT`; `publish_time DATETIME` |

All FK actions default to RESTRICT/NO ACTION except the cart/favorite cascades listed above. Products and customers referenced by historical orders cannot be physically deleted. Prefer product `status=0` or user `status=0` when history exists. All address attributes and ownership are immutable through trg_address_immutable, including unused rows; insert a replacement for any edit. Byte-identical no-op updates succeed; referenced-address deletion is restricted, while unused rows may be deleted. The five string comparisons use the user-approved binary correction to B's body. Category hierarchies must be kept acyclic by the application; the parent FK alone cannot prevent cycles. Only administrators should publish notices; the FK guarantees existence, while the application enforces that role.

## Required relationship types

| Requirement | Example | Cardinality and implementation |
| --- | --- | --- |
| One to one | Order to Payment | An order has 0..1 payment row; each payment belongs to exactly one order. `payment.order_id` is UNIQUE. All seeded orders have one row, including pending orders. There are no multiple payment attempts in this model. |
| One to many | User to Address | A user has 0..N addresses; each address belongs to exactly one user. |
| Many to one | Order to Address | Multiple orders may reference one address; every order has one address. Buyer identity is derived through its owner. |
| Many to many | Order to Product | Resolved by `order_item`; each order line refers to one order and one product. The same product may appear in many orders. |
| Self reference | Category to Category | Each category has 0..1 parent and 0..N children. |

Both LDM and PDM must show the same Order-Payment cardinality, 1:0..1: an FK on payment cannot force every order to have a payment row. Checkout should create header, lines and a pending payment within one transaction. It should also validate nonempty lines, use current product prices and reserve/decrement stock atomically. These checkout operations belong to the integrated shopping workflow, beyond C's authentication deliverable.

## Normalization and derived data

Order no longer stores buyer_id; Complaint no longer stores order_id/complainant_id. The selected 3NF model removes those former non-key dependencies. See [the adopted dependency analysis](normalization.md) and [the approved trigger-body correction](trigger-correction.md). D must still verify the authenticated caller's ownership before checkout or complaint insertion; an FK alone does not authorize a request.

All eleven primary keys are added by ALTER TABLE. Only after those keys exist do separate ALTER TABLE statements enable the nine AUTO_INCREMENT identifiers.

The order header has no single `item_id`, no `pay_method` and no stored total. A line's unit price records the sale price, independent of the current catalog price. `v_order_summary.amount` sums `quantity * unit_price` and avoids redundant order totals. `payment.amount` records the payment event amount; the checkout application must compare it to the derived order total. Cross-table payment/stock/order-state consistency is not enforced by a CHECK constraint. Historical lines should not be edited after checkout.

`v_product_browse` joins products with category name and seller username. It includes `category_id` and `seller_id` for filtering. `v_order_summary` joins Address and retains `buyer_id` as a derived output, alongside order header fields, `line_count` and line-derived `amount`. Both views are intended for reads.

## Index rationale

Foreign-key and unique indexes protect identity and joins. Additional indexes support `(category_id,status,price)` filtering, `(status,post_time)` browsing, product title prefix searches, `(address_id,order_time)` order history joined through the FK-supporting Address.user_id index, `(status,order_time)` order reporting, `(status,paid_time)` payment reports and announcement dates. A plain title index does not accelerate a leading-wildcard search such as `LIKE '%mouse%'`.

The existing Address.user_id FK index supports the ownership join; no duplicate idx_address_user is added. Exact selected metadata is compared with a live B review schema during integration tests, with only the approved five binary trigger comparisons permitted to differ.
