# Completed 3NF integration and team handoff

Member C completed [PR #5](https://github.com/Rowanne112/online-shopping-dbms/pull/5). The current sql/online_shopping.sql implements the selected 11-table, 64-column, 14-FK contract. B's 2026-12-08 synchronization matches its byte-exact address trigger and updates the tools/report. The original pre-integration task list is preserved as [dated history](history/2026-12-07/C-integration-plan.md).

The 2026-12-10 review includes D's Product CRUD, merged through [PR #8](https://github.com/Rowanne112/online-shopping-dbms/pull/8). See the [current integration review](integration-review.md) and [exact deliverable paths](deliverables.md). The course requires CRUD for one entity; complete checkout/payment processing is an optional extension.

## Authoritative files

- [Current SQL](../../sql/online_shopping.sql) is the fresh-install script, including fixtures.
- [Selected LDM](../../models/member-b/normalization/OnlineShopping_3NF.ldm), [selected PDM](../../models/member-b/normalization/OnlineShopping_3NF.pdm) and [dictionary](data-dictionary.md) describe that implementation.
- [Review DDL](sql/normalized_schema_review.sql) creates a new scratch copy without fixtures. It is not an ALTER migration.
- The older 67-column pair is checked against [frozen historical SQL](history/2026-12-03/online_shopping.sql), not against the current script.

## Implemented changes

Order.buyer_id, Complaint.order_id and Complaint.complainant_id are removed. Order ownership follows Address.user_id; complaint ownership follows Order Item -> Order -> Address. Four former ownership FKs were replaced by two FKs, three redundant composite superkeys were removed, and idx_order_address_time replaced the former buyer/time index. The summary view retains buyer_id as a derived output.

The inventory is 11 tables, 64 columns, 14 FKs, 11 PKs, 7 additional UNIQUE constraints, 12 CHECK expressions, 7 explicit workload indexes, 2 views and 1 trigger. User/authentication field contracts are unchanged. C's dated acceptance record covers its own integrated run; B does not re-label that result as a new authentication run.

## Address correction synchronized by B

C found that the original B trigger accepted case/accent/PAD SPACE variants under utf8mb4_unicode_ci. The approved correction casts both operands AS BINARY for recipient, phone, region, street and postal_code. B's factory, selected native PDM and review DDL now contain that same body. See [the correction record](../member-c/trigger-correction.md).

All address values/ownership are immutable on UPDATE. Insert a replacement row for an edit; a no-op update succeeds. FKs restrict deletion of referenced rows. Checkout and complaint actions still require request-level ownership checks in D's application.

## Current verification and responsibilities

B's current [59-check run](evidence/optimization/validation.json) compares C's live metadata with generated review SQL, preserves 137 rows, checks ownership/constraints and byte-exact updates, and matches E's nine reports against the committed TSV. Fresh imports independently evaluate omitted timestamp defaults; those generated times are excluded from cross-import value comparison. The owned server is stopped and its port checked.

| Owner | Remaining handoff |
| --- | --- |
| B | Maintain current native models, source-driven audit and matching report/figures. |
| C | Maintain integrated SQL/authentication and its acceptance evidence; no additional C code change is requested by this B synchronization. |
| D | Product CRUD is merged; finalize the presentation and demonstration. If optional checkout/complaint features are added, validate ownership, use replacement addresses, preserve line prices and handle stock/payment transitions transactionally. |
| E | Use the integrated ownership joins; the merged nine reports already passed the comparison. |
| A / group leader | Use the selected 3NF figures/report, combine team materials and verify the whole application before final submission. |

Retained-data installations require a backup and coordinated migration. This B authoring/verification work creates only owned scratch databases and does not reset any shared database.
