# Adopted 3NF design and ownership boundary

On 2026-12-07, the team adopted Member B's [selected design](../member-b/normalization.md) through PR #3. Member C now implements [the exact integration checklist](../member-b/C-integration.md) in sql/online_shopping.sql. The former 67-column schema and its 3NF exceptions are historical, not the current contract.

## Dependencies and reconstruction

Previously, Order stored order_id -> address_id -> buyer_id, with address_id not a superkey of Order. The selected Order stores only order_id, address_id, status and order_time. Buyer identity is derived through Order.address_id -> Address.user_id. There is no stored buyer_id attribute in Order.

Previously, Complaint stored order_item_id -> order_id -> complainant_id even though multiple complaints could concern one line. The selected Complaint stores order_item_id with the complaint's own attributes. Derive its order and permitted author through Complaint -> Order Item -> Order -> Address -> User. Complaint no longer stores order_id or complainant_id.

Mandatory FKs and parent identifiers yield exactly one parent at each step, so these joins reconstruct the removed values without multiplying rows. All twelve original order buyers and ten complaint order/author pairs are checked against the pre-integration fixtures. The three former composite superkeys are removed; UNIQUE(order_id,product_id) and UNIQUE(payment.order_id) remain.

Under B's stated identifier and business dependencies, the selected eleven-table model is in 3NF. This conclusion is scoped to those declared rules. Historical order-line unit_price is not determined by current Product.price. Payment.amount is a simulated event value; the checkout application must compare it with the line-derived total. Nullable UNIQUE email and transaction_ref are not treated as mandatory relational candidate keys.

## Immutable addresses and approved trigger correction

All seven Address attributes, including its identifier and owner, are immutable on UPDATE. Insert a replacement row for an edit, including an unused address. A byte-identical no-op update succeeds. Referenced addresses cannot be deleted because of the order FK; unused addresses may be deleted.

B's original trigger compares strings with the column collation. On the actual utf8mb4_unicode_ci server, changing recipient from Alex Demo to ALEX DEMO succeeded. The user explicitly approved a minimal correction: compare the five string attributes using CAST(... AS BINARY) with the existing null-safe equality operator. Identifier comparisons and the trigger's remaining structure/message are unchanged. Case, accent and trailing-space changes are rejected. See [the trigger correction record](trigger-correction.md). B must synchronize this trigger body in its PDM/review DDL; C does not edit B's files.

## Application authorization remains necessary

An FK establishes that an address or order line exists; it does not identify the HTTP caller. D must check that a chosen address belongs to the authenticated user before checkout, and that a complaint's line traces to that user before insertion. Do not accept a client-supplied buyer/complainant identifier as authority. Gift shipping or independently owned delivery addresses would require a revised business model.

Category cycles, administrator-only announcements, nonempty checkout, stock reservation, finalized line-price preservation and cross-table order/payment state changes remain application rules. C's integration does not claim D's transactions or the whole team's final acceptance.
