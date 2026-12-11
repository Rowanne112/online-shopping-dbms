# Selected 3NF relationship contract

These cardinalities describe the integrated selected 3NF design in the current team SQL. `0..N` means zero or many; `1` means exactly one. An FK does not require a parent to already have a child.

| Parent -> child | Participation | Physical constraint |
| --- | --- | --- |
| category → category | 0..N children; 0..1 parent | fk_category_parent |
| user → product | 0..N children; 1 parent | fk_product_seller |
| category → product | 0..N children; 1 parent | fk_product_category |
| user → address | 0..N children; 1 parent | fk_address_user |
| address → order | 0..N children; 1 parent | fk_order_address |
| order → order_item | 0..N children; 1 parent | fk_order_item_order |
| product → order_item | 0..N children; 1 parent | fk_order_item_product |
| order → payment | 0..1 children; 1 parent | fk_payment_order |
| user → favorite | 0..N children; 1 parent | fk_favorite_user |
| product → favorite | 0..N children; 1 parent | fk_favorite_product |
| user → cart | 0..N children; 1 parent | fk_cart_user |
| product → cart | 0..N children; 1 parent | fk_cart_product |
| order_item → complaint | 0..N children; 1 parent | fk_complaint_order_item |
| user → notice | 0..N children; 1 parent | fk_notice_publisher |

## Four required relationship types

- **1:1:** Order-Payment is optional on the Payment side: 0..1 payment rows per order, one order per payment, enforced by UNIQUE(payment.order_id).
- **1:N:** One User owns 0..N Addresses; every Address has one User.
- **N:1:** Many Orders refer to one Address; every Order has one Address. Its buyer is derived through that parent.
- **N:N:** Order-Product is resolved through Order Item. UNIQUE(order_id,product_id), quantity and historical unit_price belong to the association. Cart/Favorite resolve two additional User-Product N:N associations.

The selected LDM contains 14 resolved relationships plus one non-generating Order-Product N:N summary, shown in diagram 04. The selected PDM has only the 14 resolved FKs. Do not generate a second association table from the summary.

## Workflow rules

Checkout must require lines, validate the authenticated owner of the selected address, preserve line prices and handle stock/payment state in a transaction. Complaint authorization follows its line to the buyer. The selected trigger enforces immutable Address values; FKs prevent referenced-address deletion. Category cycles, administrator-only notices and cross-table state transitions remain application rules.
