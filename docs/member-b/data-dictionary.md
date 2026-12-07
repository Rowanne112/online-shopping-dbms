# Selected 3NF data dictionary

This is the adopted Member B target: 11 tables, 64 columns and 14 FKs. It follows [the selected review DDL](sql/normalized_schema_review.sql), obtained from the current team SQL by the documented normalization transformation. Member C must integrate it; the unchanged shared SQL is a pre-integration reference. PK = primary key; UQ = UNIQUE.

## user

Customers and administrators with account credentials and status.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| user_id | int | No | PK; AUTO_INCREMENT |
| username | varchar(32) | No | UQ (username) |
| password | varchar(255) | No | PHP password_hash output; never MD5 or plaintext |
| role | enum('user','admin') | No | DEFAULT 'user' |
| phone | varchar(20) | No | Scalar value |
| email | varchar(254) | Yes | UQ (email) |
| status | tinyint | No | DEFAULT 1; 1 active, 0 frozen |
| register_time | datetime | No | DEFAULT CURRENT_TIMESTAMP |

SQL CHECK expressions:

- `ck_user_status`: `status IN (0,1)`.

## category

A product taxonomy with optional parent categories.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| category_id | int | No | PK; AUTO_INCREMENT |
| parent_id | int | Yes | FK category.category_id |
| name | varchar(64) | No | UQ (name) |

## product

Catalog entries, seller, category, SKU, current price and available stock.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| product_id | int | No | PK; AUTO_INCREMENT |
| seller_id | int | No | FK user.user_id |
| category_id | int | No | FK category.category_id |
| sku | varchar(40) | No | UQ (sku) |
| title | varchar(128) | No | Scalar value |
| description | text | No | Scalar value |
| specification | varchar(255) | No | DEFAULT '' |
| price | decimal(10,2) | No | Scalar value |
| stock | int | No | DEFAULT 0 |
| status | tinyint | No | DEFAULT 1; 1 listed, 0 unlisted |
| post_time | datetime | No | DEFAULT CURRENT_TIMESTAMP |

SQL CHECK expressions:

- `ck_product_price`: `price > 0`.
- `ck_product_stock`: `stock >= 0`.
- `ck_product_status`: `status IN (0,1)`.

## address

Immutable buyer-owned shipping destinations; edits insert a replacement row.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| address_id | int | No | PK; AUTO_INCREMENT |
| user_id | int | No | FK user.user_id |
| recipient | varchar(64) | No | Scalar value |
| phone | varchar(20) | No | Scalar value |
| region | varchar(128) | No | Scalar value |
| street | varchar(255) | No | Scalar value |
| postal_code | varchar(16) | No | Scalar value |

## order

Order headers, shipping address, state and creation time; buyer derived through Address.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| order_id | int | No | PK; AUTO_INCREMENT |
| address_id | int | No | FK address.address_id |
| status | tinyint | No | DEFAULT 0; 0 pending, 1 paid, 2 completed, 3 cancelled |
| order_time | datetime | No | DEFAULT CURRENT_TIMESTAMP |

SQL CHECK expressions:

- `ck_order_status`: `status IN (0,1,2,3)`.

## order_item

The Order–Product association with quantity and historical sale price.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| order_item_id | int | No | PK; AUTO_INCREMENT |
| order_id | int | No | UQ (order_id, product_id); FK order.order_id |
| product_id | int | No | UQ (order_id, product_id); FK product.product_id |
| quantity | int | No | Scalar value |
| unit_price | decimal(10,2) | No | Immutable price snapshot at checkout |

SQL CHECK expressions:

- `ck_order_item_quantity`: `quantity BETWEEN 1 AND 9999`.
- `ck_order_item_price`: `unit_price > 0`.

## payment

At most one simulated payment record for each order.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| payment_id | int | No | PK; AUTO_INCREMENT |
| order_id | int | No | UQ (order_id); FK order.order_id |
| amount | decimal(12,2) | No | Scalar value |
| method | enum('alipay','wechat','card') | No | DEFAULT 'card' |
| status | enum('pending','success','failed') | No | DEFAULT 'pending' |
| transaction_ref | varchar(64) | Yes | UQ (transaction_ref) |
| paid_time | datetime | Yes | Scalar value |

SQL CHECK expressions:

- `ck_payment_amount`: `amount > 0`.
- `ck_payment_success`: `(status='success' AND paid_time IS NOT NULL AND transaction_ref IS NOT NULL) OR (status<>'success' AND paid_time IS NULL)`.

## favorite

The User–Product association for saved products.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| user_id | int | No | PK; FK user.user_id |
| product_id | int | No | PK; FK product.product_id |
| fav_time | datetime | No | DEFAULT CURRENT_TIMESTAMP |

## cart

The User–Product association for cart lines and quantities.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| user_id | int | No | PK; FK user.user_id |
| product_id | int | No | PK; FK product.product_id |
| quantity | int | No | DEFAULT 1 |
| add_time | datetime | No | DEFAULT CURRENT_TIMESTAMP |

SQL CHECK expressions:

- `ck_cart_quantity`: `quantity BETWEEN 1 AND 9999`.

## complaint

A buyer complaint about a particular order line and its handling state.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| complaint_id | int | No | PK; AUTO_INCREMENT |
| order_item_id | int | No | FK order_item.order_item_id |
| category | enum('not_as_described','not_delivered','damaged','other') | No | Scalar value |
| reason | varchar(255) | No | Scalar value |
| handle_advice | varchar(255) | Yes | Scalar value |
| handle_time | datetime | Yes | Scalar value |
| status | tinyint | No | DEFAULT 0; 0 pending, 1 handled |

SQL CHECK expressions:

- `ck_complaint_status`: `status IN (0,1)`.
- `ck_complaint_handling`: `(status=0 AND handle_time IS NULL) OR (status=1 AND handle_time IS NOT NULL AND handle_advice IS NOT NULL)`.

## notice

Announcements published by an existing user; the application checks the administrator role.

| Attribute | MySQL type | NULL allowed | Keys, defaults and meaning |
| --- | --- | --- | --- |
| notice_id | int | No | PK; AUTO_INCREMENT |
| publisher_id | int | No | FK user.user_id |
| title | varchar(128) | No | Scalar value |
| content | text | No | Scalar value |
| publish_time | datetime | No | DEFAULT CURRENT_TIMESTAMP |

## Derived ownership and history

Order does not store buyer_id; read it through Address.user_id. Complaint stores only order_item_id for its ownership path. Address rows are immutable on UPDATE: insert a replacement row to edit. The order summary view retains a derived buyer_id output. See [C integration](C-integration.md).
