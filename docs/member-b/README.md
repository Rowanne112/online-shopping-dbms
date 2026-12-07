# Member B - Online Shopping Database Design

This directory is the handoff for **course sections 2.1 (LDM) and 2.2 (PDM), 20 points in total**. It supplies editable PowerDesigner models, diagram exports, database-design explanations, researched optimizations and reproducible verification.

The implementation baseline is team commit [`d10b6f0`](https://github.com/Rowanne112/online-shopping-dbms/commit/d10b6f0d9c2c1be00f149cd8e34d3d0c5e8501c2), integrated through PRs [#1](https://github.com/Rowanne112/online-shopping-dbms/pull/1) and [#2](https://github.com/Rowanne112/online-shopping-dbms/pull/2). B selects the optimized 3NF contract on `zhanghan/member-b-models`. Member C's shared SQL integration is the next step; see [C's exact change checklist](C-integration.md).

## 1. Adopted design: use the optimized 3NF pair

| Track | Open these source files | Meaning |
| --- | --- | --- |
| Pre-integration SQL reference | [OnlineShopping.ldm](../../models/member-b/OnlineShopping.ldm), [OnlineShopping.pdm](../../models/member-b/OnlineShopping.pdm) | Matches the team's current [online_shopping.sql](../../sql/online_shopping.sql) and published field contract. Keep this pair for C to compare against the pre-integration schema; it is not B's selected final model. |
| **Selected 3NF design** | [Selected LDM](../../models/member-b/normalization/OnlineShopping_3NF.ldm), [selected PDM](../../models/member-b/normalization/OnlineShopping_3NF.pdm) | Removes the documented redundant columns, eliminates a redundant explicit index declaration, and includes an address-immutability trigger. This pair is **B's adopted target**. C must integrate it before the application can be described as running this schema. |

| Property | Current SQL reference | Selected 3NF design |
| --- | --- | --- |
| Entities / tables | 11 | 11 |
| Attributes / columns | 67 | 64 |
| Physical foreign keys | 16 | 14 |
| Primary keys | 11 | 11 |
| Additional UNIQUE constraints | 10 | 7 |
| SQL CHECK expressions | 12 | 12 |
| Explicit workload indexes | 7 | 7 |
| Read views | 2 | 2 |
| Triggers | 0 | 1, trg_address_immutable |
| LDM relationships | 16 resolved + 1 non-generating N:N summary | 14 resolved + 1 non-generating N:N summary |

The current SQL reference has Order/Complaint 3NF exceptions. B has selected the normalized design: use its dictionary, 3nf-ldm-* / 3nf-pdm-* figures and report as the target. The shared SQL is unchanged until C follows up. Do not describe that unchanged application as already migrated. The [decision](normalization.md) and [C checklist](C-integration.md) explain the exact integration.

**Suggested review order:** open the selected native pair, `3nf-ldm-04.png` for the four relationship types, `3nf-ldm-01.png` and `3nf-pdm-01.png` for the complete selected design, then [C-integration.md](C-integration.md) and [research/evidence](research.md). The older ldm-*/pdm-* figures document only the reference schema.

## 2. How this satisfies the assignment

The supplied course requirements ask for at least ten entities; one-to-one, one-to-many, many-to-one and many-to-many relationships; accurate cardinalities; a MySQL-oriented PDM; normalization; and efficient indexes. The original text asks to reduce redundancy, while the team role sheet sets a stricter 3NF target for B.

| Course item | B's concrete evidence |
| --- | --- |
| A modeling tool such as PowerDesigner / ERwin | Four editable native files saved and reopened with PowerDesigner 16.7.1.6488; [native record](evidence/native-model-check.json). |
| At least 10 entities | User, Category, Product, Address, Order, Order Item, Payment, Favorite, Cart, Complaint and Notice. |
| Four relationship types and min/max participation | Native LDM diagram 04 and the full [cardinality matrix](relationships.md). |
| Translate LDM into PDM | Types, keys, FK tuples, nullability, defaults and generated identifiers are checked against the shared implementation SQL or documented normalized transformation. |
| Normalize to reduce redundancy | Formal Order/Complaint dependency analysis, the adopted 3NF pair, and fixture reconstruction checks. |
| MySQL optimizations and indexes | Seven workload indexes, removal of the duplicate address-index declaration, native selected trigger, [DDL for review](sql/normalized_schema_review.sql), and eight captured plans. |
| English materials for the combined report | [Editable Word contribution](database-design.docx), [PDF](database-design.pdf), [Markdown contribution](report-section.md), dictionary, figures and research references. |

B owns modeling/design. C owns the integrated database/authentication module; D owns Product CRUD and the demonstration; E owns the nine complex-query deliverables; A combines the English report. The plan probes here do not replace E's work or claim that D's application integration is complete.

## 3. Files to hand to the group leader

```text
models/member-b/
  OnlineShopping.ldm
  OnlineShopping.pdm
  normalization/
    OnlineShopping_3NF.ldm
    OnlineShopping_3NF.pdm

docs/member-b/
  README.md                    Detailed handoff
  database-design.docx/.pdf    English report contribution
  report-section.md           Copyable report text
  data-dictionary.md          All 64 selected fields, types and keys
  relationships.md            All 14 selected FK tuples/cardinalities
  normalization.md            Dependencies, decomposition and integration impact
  research.md                 Primary sources and decisions
  C-integration.md            Exact C schema/fixture/test checklist
  PR.md                       PR scope and validation
  diagrams/                   14 PNG views and 14 vector EMF exports
  sql/
    normalized_schema_review.sql
    explain_probes.sql          Current-SQL reference only
    selected_explain_probes.sql Selected 3NF probes
  evidence/                   Native/model/document/live-MySQL results

tools/member_b/                Builders, verifiers and dependency lists
```

The group leader should include the selected 3NF native pair, matching 3nf-* figures and design explanation in the final team submission. The older current-SQL pair is a comparison aid, not the final design. Internal `.local/` directories, MySQL data directories, PowerDesigner `.pdb/.ldb` backups and local credentials are excluded. No PowerDesigner/MySQL installer is part of B's submission.

PNG files are native PowerDesigner exports with outer white margins trimmed. EMF files retain vectors for Word/PPT. The exports are diagrams; they are not claimed to be application screenshots or database-console captures.

## 4. Open and demonstrate the models

Only someone who edits the models needs PowerDesigner. Other teammates can review the PNG/PDF files or place the EMF files in their report/slides.

1. Open the desired `.ldm` or `.pdm` using **File > Open** in PowerDesigner.
2. Expand Logical Diagrams or Physical Diagrams in the model browser.
3. Start with `01 All tables and keys`; use `02 Orders payments and complaints` and `03 Users and catalog` for field-level inspection.
4. In the LDM, use `04 Cardinality examples` to explain 1:1, 1:N, N:1 and N:N.
5. Open the Order-Payment relationship properties to show the dominant Order end and optional Payment participation.
6. In the optimized selected PDM, expand Address > Triggers to inspect `trg_address_immutable`. The native trigger definition matches the review DDL.

The installed DBMS definition is labelled **MySQL 5.0** because that is the available PowerDesigner resource. The runtime contract is **Oracle MySQL 8.0.31+**, and the verified engine is **8.0.46**. The definition label is not evidence of a running engine version. Use the current shared SQL for the implementation or the tested review DDL for a fresh proposal database; do not overwrite C's script with generated DDL from the older template.

## 5. Entity, key and relationship decisions

Read the [full dictionary](data-dictionary.md) before changing a field. Identifiers are lowercase; quote the reserved table name as `` `order` `` in SQL.

- **1:1:** an Order has 0..1 Payment rows; each Payment has exactly one Order. UNIQUE(payment.order_id) sets the maximum. A new order may exist before a payment row, so the diagram does not invent mandatory payment participation.
- **1:N:** a User has 0..N Addresses, each owned by one User.
- **N:1:** use Order-Address in the selected pair: many orders reference one address; the buyer is derived through its owner. The old Order-User link exists only in the current-SQL reference.
- **N:N:** Order-Product resolves through Order Item, which stores quantity and the historical sale price. Favorite and Cart resolve two more User-Product associations.

The LDM's extra Order-Product summary has generation disabled. It explains a business relationship already implemented by Order Item; it must not generate another table or FK. The diagram retains 0..N order lines because SQL permits an assembling/empty header. Checkout must require a nonempty order before completion. [SAP's relationship documentation](https://help.sap.com/docs/SAP_POWERDESIGNER/1f914d86319d43b7b2402532666583c0/569b448601844d57afb95270c7b98c2b.html) supports distinguishing relationship type, participation and dominant direction.

## 6. Normalization and historical data

Under the current ownership rules, Address determines its owner. Keeping both Order.address_id and Order.buyer_id therefore creates a transitive dependency. Complaint also duplicates the order and buyer derivable from its Order Item. Composite FKs keep copies consistent but do not make these determinants candidate keys. The [dependency analysis](normalization.md) applies the [normalization principles](https://support.microsoft.com/en-us/access/database-design-basics) to this schema.

The selected 3NF design removes exactly:

```text
order.buyer_id
complaint.order_id
complaint.complainant_id
```

Buyer ownership is reconstructed through Order -> Address -> User; complaint ownership follows Complaint -> Order Item -> Order -> Address. The runner checked all retained fixture rows and found no reconstruction mismatches.

**Historical-address rule:** selected Address values and ownership cannot change on UPDATE. Insert a replacement address row for an edit. `trg_address_immutable` rejects changes, permits a no-op, and leaves FK protection of referenced-row deletion in place. An unused row can be deleted. This deliberately applies even to unused-address edits, so there is no cross-table order-existence query in the guard. It prevents an address edit from silently changing the buyer or shipping data of an old order. The trigger and its tests are detailed in [research.md](research.md).

The rule follows the project's buyer-owned address semantics. Gift shipping or an order buyer independent of address ownership needs a revised design. Checkout must still check that the selected address belongs to the authenticated user; an FK does not authenticate a web request.

## 7. Index optimization and observed plans

The earlier normalized draft declared idx_address_user in addition to the Address.user_id FK. It now relies on the required supporting index. The real server has one user_id index named fk_address_user. InnoDB can create/reuse such an index, so this is removal of a redundant explicit declaration, not a claim that two duplicate physical B-trees were previously stored. See [MySQL FK indexes](https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html).

| Index in the current implementation | Intended predicate / ordering |
| --- | --- |
| idx_product_category_status_price | Equality on category/status followed by a price range. |
| idx_product_status_time | Listed-product browsing by publication time. |
| idx_product_title | Equality or prefix search; it is not a general contains-search index. |
| idx_order_buyer_time | One buyer's order history in the current schema. |
| idx_order_status_time | Order status with a time range. |
| idx_payment_status_time | Payment state with a paid-time range. |
| idx_notice_time | Recent-notice ordering. |

The normalized pair replaces idx_order_buyer_time with idx_order_address_time because buyer_id is no longer stored in Order. Buyer history joins Address and can require sorting across addresses. Composite-index column order follows the [leftmost-prefix rule](https://dev.mysql.com/doc/refman/8.0/en/multiple-column-indexes.html). Avoid adding a redundant PK suffix everywhere: [InnoDB secondary records already contain the primary key](https://dev.mysql.com/doc/refman/8.0/en/innodb-index-types.html).

The recorded run used 137 fixture rows and no FORCE INDEX. Six baseline probes chose their intended keys; the ten-row Notice table was scanned. The normalized history plan chose an Order index scan and Address primary-key lookups. These are observations on this dataset, not guaranteed plans for future data.

- [All eight JSON plans](evidence/optimization/explain-plans.json)
- [One actual EXPLAIN ANALYZE execution](evidence/optimization/catalog-explain-analyze.txt)
- [Address index inventory](evidence/optimization/normalized-address-indexes.txt)
- [Twenty-four live checks](evidence/optimization/validation.json)

JSON row estimates are not actual row counts. EXPLAIN ANALYZE runs the SELECT and reports actual execution information. The run is not a production benchmark or a concurrency/load test. See [MySQL EXPLAIN](https://dev.mysql.com/doc/refman/8.0/en/explain.html).

## 8. Constraint and application boundaries

The current/selected designs preserve NOT NULL, PK/UQ, FK and twelve CHECK expressions. The native PDM groups these twelve expressions into seven table-check properties and records the original SQL names in comments; the DDL preserves all twelve individually named constraints.

A CHECK can accept UNKNOWN for NULL, so mandatory data also needs NOT NULL. The live checks separately rejected a zero price and a NULL price. Cross-table totals and nonempty checkout cannot be asserted by an ordinary row CHECK. See [MySQL CHECK semantics](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html).

D's integrated transaction must validate address ownership, lock/update stock consistently, insert a header and at least one line, snapshot unit_price, and create/update the simulated payment coherently. Order totals are derived from lines. Category acyclicity, administrator-only notices, CSRF, authorization and payment/order status transitions remain application responsibilities. Modeling checks do not claim to implement these flows.

## 9. Runtime and dependencies

| Activity | Needed |
| --- | --- |
| Read figures/report | Image/PDF viewer; Word or compatible editor for DOCX. |
| Open/edit native sources | Licensed PowerDesigner; 16.7.1.6488 was verified. |
| Read-only model audit | Python 3.9+ and lxml. |
| Rebuild figures/report | Python, authoring dependencies, Windows PowerDesigner COM; Word for PDF export. |
| Repeat live optimization validation | Oracle MySQL server/client 8.0.31+ binaries and a new owned instance directory. No PHP service is needed for this B-only run. |
| Run the team web application | Follow the [root setup](../../README.md) and [C's setup](../member-c/setup.md); their PHP/mysqli configuration remains authoritative. |

Do not infer the engine from the XAMPP control-panel label. Run `SELECT VERSION(), @@version_comment;` on the actual server. A MariaDB instance is outside the repository's stated MySQL contract; it is not treated as Oracle MySQL merely because XAMPP calls the service MySQL. Only MySQL 8.0.46 was executed here; the minimum version was not separately run.

Install only the dependency set you need:

```powershell
python -m pip install -r tools/member_b/requirements.txt
# Optional, for image/report authoring and PDF inspection:
python -m pip install -r tools/member_b/requirements-authoring.txt
```

The listed pins are the versions used for this delivery, not a claim that they are the newest available packages.

## 10. Verify the delivered models without changing them

From the repository root:

```powershell
python tools/member_b/verify_models.py audit
```

This mode reads the SQL, native models and evidence, prints a result and leaves files unchanged. It checks field order/type/nullability/defaults/identities, primary and unique keys, composite FK joins/actions, CHECK expressions, explicit indexes, views, selected trigger text and logical participation.

Native evidence includes SHA-256 of each model after normalizing CRLF to LF. A changed model with an old native record is rejected. Do not use Python -O; the verifier refuses disabled assertions. To deliberately refresh the audit record after native validation:

```powershell
python tools/member_b/verify_models.py audit --write-evidence
```

Useful records: [native reopening](evidence/native-model-check.json), [model audit](evidence/model-audit.json), [document checks](evidence/delivery-validation.json), [live optimization checks](evidence/optimization/validation.json).

## 11. Repeat the real MySQL experiment

These example binary/runtime paths must be replaced with your own paths. The instance-root **must not already exist**; choose a fresh ASCII path on Windows and a free nondefault port.

```powershell
python tools/member_b/verify_optimization.py `
  --mysql-bin 'C:\Tools\mysql-8.0\bin' `
  --instance-root 'C:\Temp\member_b_fresh_run_01' `
  --port 3327
```

The runner initializes a new data directory, binds its own server to loopback, compares the server UUID with that directory's auto.cnf, checks the data directory/port before importing, and creates two disposable schemas. It never adopts a running XAMPP/shared instance. Tests cover fixture preservation, buyer/complaint reconstruction, FK-index inventory, trigger behavior, mandatory values, CHECKs, duplicate payments and orphan references. It captures eight plans and executes one EXPLAIN ANALYZE SELECT. In finally it sends SHUTDOWN to the identity-checked instance, waits for its monitor parent and verifies that the port is closed; fallback termination is limited to its own process tree. This handles the Windows serving-child/monitor-parent arrangement. Runtime files are retained for inspection outside the submission.

The default evidence destination is this directory's `evidence/optimization/`; pass `--evidence-dir` to retain another run separately. Evidence is overwritten only when a complete run succeeds. For a read-only plan inspection on an existing development schema, select that schema in the MySQL client and source [selected_explain_probes.sql](sql/selected_explain_probes.sql) for the chosen 3NF schema. The older [explain_probes.sql](sql/explain_probes.sql) targets only the pre-integration SQL reference. That file contains EXPLAIN statements, not test mutations. It is not the 24-check runner.

## 12. Rebuild B's generated materials

Opening the delivered sources does not require rebuilding. The following authoring command intentionally overwrites B's generated models, figures and report contribution; retain edits/backups first.

```powershell
./tools/member_b/rebuild_models.ps1 -Python python
# Optional, if Word is installed and a new PDF is wanted:
./tools/member_b/render_report.ps1
```

The orchestrator performs native generation, corrects automatic FK-attribute aliases and endpoint reordering, reconstructs links, produces both model tracks, applies the researched optimization, exports/trim figures and writes new audit evidence. The independently maintained README/research notes are preserved. Native source saves may create .pdb/.ldb backups; exclude them from submission.

| Command family | Changes files / DB? |
| --- | --- |
| verify_models.py audit | Read-only. |
| audit --write-evidence | Writes the model audit JSON. |
| repair / relink / beautify / selected_ldm / pad / trim | Authoring operations; change B models or images. |
| schema_sql.py | Regenerates B's review DDL and baseline/selected probe SQL files. |
| build_handoff.py | Regenerates report, dictionary and supporting design text; preserves curated README/research. |
| verify_optimization.py | Mutates only its newly initialized owned instance; writes successful-run evidence. |

## 13. Integrating with C, D, E and A

1. **Group leader:** use the selected 3NF contract, review the B [PR scope](PR.md), and coordinate C's follow-up SQL integration. Include matching selected figures/report in the combined submission.
2. **C:** integrate the selected design using [the exact checklist](C-integration.md). Review [normalized_schema_review.sql](sql/normalized_schema_review.sql), keys, trigger privileges and fixture transformation. The DDL creates a new review database; it is not a migration and does not import source fixtures automatically.
3. **D:** derive the buyer through Address, validate the authenticated owner's selected address, insert replacement rows for address edits, and change complaint writes to order_item_id. Preserve the authentication/CSRF controls and transaction boundaries.
4. **E:** adapt the ownership joins and verify the nine query categories against the same selected schema. B's probes provide index evidence, not the graded query demonstration.
5. **A:** use the selected 3NF figures, field dictionary and report. Explain that deployment still awaits C integration; do not present the pre-integration SQL as the selected 64-column implementation.

Only the group leader submits the final combined team archive. B's package is a module handoff, not the completed whole-team submission.

## 14. Troubleshooting

| Symptom | Meaning / action |
| --- | --- |
| Native evidence is stale | A model changed after its saved native check. Reopen/save/verify it in PowerDesigner, then refresh the model audit. Do not edit the hash to silence the check. |
| Missing team SQL in a standalone B ZIP | Integrate the B folders into the baseline repository first; the shared SQL is intentionally not duplicated. |
| Extra user_id / pro_product_id attributes after LDM generation | Automatic FK migration introduced aliases. Use the authoring pipeline's repair/relink steps; do not publish a model with extra fields. |
| Nondefault port is occupied / instance-root exists | Select a new free port or a new directory; the runner refuses reuse. Do not delete unrelated database directories. |
| Address UPDATE returns SQLSTATE 45000 in the selected design | Expected immutable-row rule. Insert a replacement row; a no-op update is allowed. |
| MySQL 5.0 shown in PowerDesigner | Definition/template label only. Deployment/version proof is the actual MySQL engine and reviewed SQL. |
| A scan appears on the small Notice table | It is a legitimate cost-based choice in this fixture. Inspect plans/data before adding indexes or hints. |
| PowerDesigner COM is unavailable | Use the delivered sources/exports for review, or rebuild on an installed licensed PowerDesigner host. |

## 15. References and limitations

Primary source links, their exact use, the design trade-offs and observed plans are collected in [research.md](research.md). Findings are tied to the checked baseline and small course fixture. This delivery does not claim a production benchmark, a full application regression run, an applied shared-database migration, or an applied main-branch integration.
