# Adopted normalization decision

Member B selected the optimized 3NF design on 2026-12-07. Its eleven relations contain 64 columns, 14 FKs and seven additional UNIQUE constraints. The current shared SQL is retained as a 67-column reference until Member C integrates the selected contract; it is not represented as already migrated.

In the earlier Order relation, order_id is a candidate key and address_id determines buyer_id under the buyer-owned-address rule. The dependency order_id -> address_id -> buyer_id is transitive. A composite ownership FK checks consistency but does not remove this non-key dependency. The selected Order therefore stores address_id and derives its buyer through Address.

In the earlier Complaint relation, order_item_id determines order_id and the order determines its buyer, the only allowed complainant. Multiple complaints may concern one line. The selected Complaint stores order_item_id and removes order_id and complainant_id; its ownership path is Complaint -> Order Item -> Order -> Address -> User.

Every retained mandatory FK path reaches exactly one parent, so joining those parent relations reconstructs the three removed values without multiplying rows. The fixture reconstruction found no mismatches across the 137 source rows. Three redundant composite superkeys used solely by the old FKs are removed; the business UNIQUE keys on Order Item and Payment remain.

Under the documented identifier/business dependencies, the remaining nine relations separate their subjects. Order Item.unit_price is a historical checkout price, not the current Product price; Payment.amount records a payment event. The order total is derived from lines. Nullable UNIQUE email and transaction_ref are not assumed to be relational candidate keys.

The selected design enforces immutable Address values and ownership with trg_address_immutable, a BEFORE UPDATE trigger. All address edits insert a replacement row; no-op updates succeed and FKs restrict deletion of referenced rows. This protects historical buyers/shipping details without a concurrent order-existence read. Gift shipping or an independently owned delivery address requires a revised model. Request-level authorization still belongs in the application.

## Selected source files

[LDM](../../models/member-b/normalization/OnlineShopping_3NF.ldm) and [PDM](../../models/member-b/normalization/OnlineShopping_3NF.pdm). The older pair in models/member-b/ records the pre-integration shared SQL only.

## Exact integration work

See [C-integration.md](C-integration.md) for the three removed columns, four replaced/removed FKs, three removed superkeys, history index, immutable-address trigger, view, fixtures, tests and authorization boundary. C owns the SQL integration; D/E use this target for ongoing work.

## Research and verification

The selected native pair and review DDL passed model/native checks and 24 checks on an isolated MySQL 8.0.46 instance. Seven explicit workload indexes, one trigger and two views are represented. Eight plans were captured, without a production speedup claim. See [research](research.md) and [live validation](evidence/optimization/validation.json). No shared database migration or whole-application acceptance is claimed.
