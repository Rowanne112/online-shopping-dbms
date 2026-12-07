# Functional dependencies and normalization boundary

The physical schema preserves the field contract already handed to B, D and E. It does **not** claim that every stored relation is in strict third normal form. Composite foreign keys enforce consistency; they do not remove functional dependencies or prove 3NF.

## Order relation

`order_id` is a candidate key. Under the current rule that an order must use an address owned by its buyer, `address_id -> buyer_id` also holds in the order relation: an address belongs to exactly one user, and the composite foreign key requires that owner to be the buyer.

`address_id` is not a superkey of Order, because several orders can reuse an address. `buyer_id` is a non-prime attribute. Therefore `order_id -> address_id -> buyer_id` is a transitive dependency and Order is not strictly in 3NF under the declared rules. The unique `(order_id,buyer_id)` index is a superkey with a redundant component; it is not a separate minimal candidate key that eliminates this violation.

The retained `buyer_id` supplies the existing customer-history and authorization join contract. The composite address foreign key rejects inconsistent ownership. This is an explicit denormalization decision, not evidence of a fully normalized model.

## Complaint relation

`complaint_id` is the candidate key; multiple complaints can refer to one order line. An order line belongs to one order, so `order_item_id -> order_id`. The complaint-buyer foreign key also imposes `order_id -> complainant_id`, because only the order's buyer can complain in this model. Neither determinant is a superkey of Complaint. Thus the stored copies of `order_id` and `complainant_id` create non-key dependencies and violate strict 3NF.

The retained copies allow the current explicit order/buyer interface and let MySQL reject a line/order mismatch or a complaint by a different buyer using two composite foreign keys. That protects consistency while retaining redundancy and update restrictions. The indexes `(order_item_id,order_id)` and `(order_id,buyer_id)` exist to support these composite references; their uniqueness does not prove normalization.

## Other relations and business rules

User, Category, Product, Address, Order Item, Payment, Favorite, Cart and Notice separate their main subjects under the stated identifier and business-key dependencies. Order-line `unit_price` is the agreed sale-price snapshot, not a value determined by `product_id` alone. The order total is derived by a view. Payment amount records a simulated payment event and must be checked against the order total by checkout. These design choices do not establish a formal 3NF proof for all possible unstated business rules.

Address details and order-line prices are not made immutable by a trigger. The integrated application must append a new address instead of changing one used by historical orders and must not edit finalized line prices. Category cycles, administrator-only notice publication, nonempty checkout, stock reservation and cross-table order/payment status transitions also require application logic. Member C does not claim that foreign keys or CHECK constraints enforce those workflow rules.

## Decision required from B, D, E and the group leader

There are two reviewable options. The current delivery retains the redundant fields and documents the two 3NF exceptions to avoid silently breaking teammates' queries. If the rubric requires every physical relation to be strictly in 3NF, B must approve a revised model before the team presents that claim.

A minimal alternative under the current ownership rules would remove `order.buyer_id` and derive the buyer through Address, then remove `complaint.order_id` and `complaint.complainant_id` and derive them through Order Item and Order. D/E queries and the read views would need coordinated updates. Buyer semantics, historical-address handling and any future ability to ship to another person's address must be agreed before choosing that decomposition. No such field removal or compatibility view has been applied in this delivery.

Member C's SQL/authentication patch can be reviewed as-is. An unconditional "all physical tables satisfy 3NF" or whole-team final-acceptance claim remains blocked on the team's normalization decision.
