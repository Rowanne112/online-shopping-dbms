# Adopted normalization decision

Member C integrated the selected 3NF contract through PR #5 on 2026-12-07. The current SQL and selected native models contain eleven tables, 64 columns, 14 FKs and seven additional UNIQUE constraints. B synchronized the byte-exact address rule on 2026-12-08. The older 67-column design is a frozen historical reference, not the running schema.

In the earlier Order relation, order_id is a candidate key and address_id determines buyer_id under the buyer-owned-address rule. The dependency order_id -> address_id -> buyer_id is transitive. A composite ownership FK checks consistency but does not remove this non-key dependency. The selected Order therefore stores address_id and derives its buyer through Address.

In the earlier Complaint relation, order_item_id determines order_id and the order determines its buyer, the only allowed complainant. Multiple complaints may concern one line. The selected Complaint stores order_item_id and removes order_id and complainant_id; its ownership path is Complaint -> Order Item -> Order -> Address -> User.

Every retained mandatory FK path reaches exactly one parent, so joining those parent relations reconstructs the three removed values without multiplying rows. The checks preserve 137 rows and reconstruct the removed ownership values without mismatches. Omitted CURRENT_TIMESTAMP defaults are evaluated separately by each fresh import. Three redundant composite superkeys used solely by the old FKs are removed; the business UNIQUE keys on Order Item and Payment remain.

Under the documented identifier/business dependencies, the remaining nine relations separate their subjects. Order Item.unit_price is a historical checkout price, not the current Product price; Payment.amount records a payment event. The order total is derived from lines. Nullable UNIQUE email and transaction_ref are not assumed to be relational candidate keys.

The integrated design enforces immutable Address values and ownership with trg_address_immutable, a BEFORE UPDATE trigger. Its five string comparisons cast both values AS BINARY, so case, accent and trailing-space edits are rejected. All address edits insert a replacement row; no-op updates succeed and FKs restrict deletion of referenced rows. This protects historical buyers/shipping details without a concurrent order-existence read. Gift shipping or an independently owned delivery address requires a revised model. Request-level authorization still belongs in the application.

## Selected source files

[LDM](../../models/member-b/normalization/OnlineShopping_3NF.ldm) and [PDM](../../models/member-b/normalization/OnlineShopping_3NF.pdm). The older pair in models/member-b/ records the frozen historical 67-column SQL only; it is checked against history/2026-12-03/online_shopping.sql.

## Exact integration work

See [C-integration.md](C-integration.md) for the three removed columns, four replaced/removed FKs, three removed superkeys, history index, immutable-address trigger, view, fixtures, tests and authorization boundary. C completed the SQL integration in PR #5. D/E use the integrated ownership paths; B now matches the approved byte-exact trigger.

## Research and verification

The synchronized native pair and review DDL passed model/native checks and 59 checks on an isolated MySQL 8.0.46 instance. Seven explicit workload indexes, one trigger and two views are represented. Eight plans were captured, without a production speedup claim. See [research](research.md) and [live validation](evidence/optimization/validation.json). No shared database migration or whole-application acceptance is claimed.
