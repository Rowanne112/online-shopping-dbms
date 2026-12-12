# Selected 3NF deliverable index

This index records the actual repository paths for B's final modeling handoff and the related team modules. B's synchronization [PR #7](https://github.com/Rowanne112/online-shopping-dbms/pull/7) is merged. The [2026-12-12 tooling review](tooling-hardening.md) covers main `3eec92d`, including the subsequent Product UI/logic updates. The earlier 2026-12-10 integration review is retained as dated evidence.

## B: files to submit

| Deliverable | Current path | Notes |
| --- | --- | --- |
| Editable logical model | [OnlineShopping_3NF.ldm](../../models/member-b/normalization/OnlineShopping_3NF.ldm) | 11 entities, 64 attributes, 14 resolved links plus a non-generating N:N summary. |
| Editable physical model | [OnlineShopping_3NF.pdm](../../models/member-b/normalization/OnlineShopping_3NF.pdm) | 11 tables, 64 columns, 14 FKs; approved byte-exact address trigger. |
| Logical model PDF | [01_LDM.pdf](01_LDM.pdf) | Four bookmarked native diagram views, including the four required relationship types. |
| Physical model PDF | [02_PDM.pdf](02_PDM.pdf) | Three bookmarked native diagram views. |
| Figures for report/PPT | [LDM overview](diagrams/3nf-ldm-01.png), [relationship types](diagrams/3nf-ldm-04.png), [PDM overview](diagrams/3nf-pdm-01.png) | All `3nf-*` PNG/EMF exports are in the same folder. Use EMF for vector reuse. |
| English contribution | [Word](database-design.docx), [PDF](database-design.pdf), [copyable text](report-section.md) | B's contribution, not the team's completed combined report. |
| Design detail | [Dictionary](data-dictionary.md), [relationships](relationships.md), [normalization](normalization.md), [research](research.md) | Current design and its documented assumptions. |
| Handoff and evidence | [README](README.md), [C handoff](C-integration.md), [integration review](integration-review.md) | Current versus historical results are kept separate. |

The course asks for editable model sources and exports; it does not prescribe the literal filename `docs/01_LDM.pdf`. The published file here is `docs/member-b/01_LDM.pdf`. Use the links above rather than guessing a root-level filename. The older `models/member-b/OnlineShopping.*` pair is a historical 67-column comparison, not the final model.

## Related C, D and E paths

| Module | Actual entry | Current scope |
| --- | --- | --- |
| C database | [online_shopping.sql](../../sql/online_shopping.sql) | Current fresh-install script and 137 seed rows. |
| C users | [Setup](../member-c/setup.md), [sign-in/registration](../../web/index.php) | Authentication and environment configuration. |
| D Product CRUD | [product.php](../../web/product.php), [acceptance/handoff](../d-acceptance-and-integration.md) | One-entity CRUD merged in PR #8. Open `product.php` after sign-in; the old `home.php`/`admin.php` routes remain intercepted. |
| D presentation | [Draft deck](../DBMS-Online-Shopping-Demo-D.pptx), [outline](../demo-ppt-D.md) | Draft with placeholders; the team must finalize its slides and demonstration. |
| E reports | [README and screenshots](../member-e/README.md), [demo.sql](../../sql/member_e/demo.sql), [query page](../../web/queries.php) | Nine reports are merged in PR #4. The administrator query page executes the SQL files below. |

There is no `sql/04_九类SQL.sql` bundle. E's real paths are:

| Required category | SQL file |
| --- | --- |
| Single-table query | [01_restock.sql](../../sql/member_e/01_restock.sql) |
| Inner, outer and self joins | [02_category_directory.sql](../../sql/member_e/02_category_directory.sql) |
| Aggregation, GROUP BY and ORDER BY | [03_category_sales.sql](../../sql/member_e/03_category_sales.sql) |
| Date/time functions | [04_payment_timing.sql](../../sql/member_e/04_payment_timing.sql) |
| Subquery | [05_large_orders.sql](../../sql/member_e/05_large_orders.sql) |
| Correlated subquery | [06_alternatives.sql](../../sql/member_e/06_alternatives.sql) |
| UNION, INTERSECT and EXCEPT | [07_shopping_sets.sql](../../sql/member_e/07_shopping_sets.sql) |
| Multi-table join | [08_receipt_lines.sql](../../sql/member_e/08_receipt_lines.sql) |
| Division | [09_category_buyers.sql](../../sql/member_e/09_category_buyers.sql) |

## Remaining team work

B's selected design and the current C/D/E modules pass the checks described in the latest tooling review. The group leader should review the tooling follow-up, include A's English report with the model/query/UI evidence, finalize the presentation and verify the final submission archive. No team deadline or completion of an unreviewed report is inferred here.

Product CRUD satisfies the assignment's one-entity data-management requirement. A full checkout, stock-decrement or payment workflow is not required by that statement. If the team chooses to add those features, the ownership and transaction rules in B/C's handoff still apply.
