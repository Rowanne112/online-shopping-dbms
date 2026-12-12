# Member B: integrated 3NF database design

Use the selected **OnlineShopping_3NF.ldm / .pdm** pair for the final modeling submission. Member C integrated this contract through [PR #5](https://github.com/Rowanne112/online-shopping-dbms/pull/5); the current shared SQL has **11 tables, 64 columns and 14 foreign keys**. This 2026-12-08 synchronization updates B's trigger, tools, report and evidence to that implementation.

The schema synchronization was validated against [main e4d3e75](https://github.com/Rowanne112/online-shopping-dbms/commit/e4d3e7569c8595e3934dfae950358ffc94db9042). The 2026-12-10 integration review includes [main 9984d3d](https://github.com/Rowanne112/online-shopping-dbms/commit/9984d3dd85217926d563a87d01279752c6cac649), which adds D's Product CRUD through [PR #8](https://github.com/Rowanne112/online-shopping-dbms/pull/8); the shared SQL is unchanged. B's original [PR #3](https://github.com/Rowanne112/online-shopping-dbms/pull/3) and E's [PR #4](https://github.com/Rowanne112/online-shopping-dbms/pull/4) are merged. The older 67-column models are historical references; they are not the current database.

For exact file paths, standalone model PDFs, the nine query scripts and integration evidence, start with the [deliverable index](deliverables.md). Check existing paths before interpreting an old expected filename as a missing contribution.

**Tooling update, 2026-12-12:** PR #7 is merged. The [tooling review](tooling-hardening.md) checks main `3eec92d`, fixes parser/audit/publication edge cases and adds bounded content caches. It records 50 B regressions, a fresh 59-check MySQL experiment and 77 current C/D integration tests. The delivered model fields and report content are preserved.

## 1. Open the correct files

| Purpose | Files | Meaning |
| --- | --- | --- |
| **Current selected design** | [3NF LDM](../../models/member-b/normalization/OnlineShopping_3NF.ldm), [3NF PDM](../../models/member-b/normalization/OnlineShopping_3NF.pdm) | Matches the current [online_shopping.sql](../../sql/online_shopping.sql), including the approved byte-exact trigger. Use these files and the 3nf-* figures. |
| Standalone diagram PDFs | [LDM, four views](01_LDM.pdf), [PDM, three views](02_PDM.pdf) | One native PNG export per page, with bookmarks and the editable source path. Native EMFs remain available for vector reuse. |
| Historical comparison | [67-column LDM](../../models/member-b/OnlineShopping.ldm), [67-column PDM](../../models/member-b/OnlineShopping.pdm) | Records the former d10b6f0 schema. Checked only against its [frozen SQL](history/2026-12-03/online_shopping.sql). |

| Property | Current 3NF | Historical reference |
| --- | --- | --- |
| Tables / LDM entities | 11 | 11 |
| Columns / attributes | 64 | 67 |
| Physical FKs | 14 | 16 |
| Primary keys | 11 | 11 |
| Additional UNIQUE constraints | 7 | 10 |
| SQL CHECK expressions | 12 | 12 |
| Explicit workload indexes | 7 | 7 |
| Views | 2 | 2 |
| Triggers | 1 | 0 |
| Resolved LDM links plus N:N summary | 14 + 1 | 16 + 1 |

The extra N:N summary has generation disabled. It explains Order-Product through Order Item and must not generate another association table.

Suggested review order: `3nf-ldm-04.png` for cardinalities, `3nf-ldm-01.png` and `3nf-pdm-01.png` for the whole design, then the dictionary, normalization decision and current handoff.

## 2. Assignment coverage and ownership

This supplies B's course sections **2.1 LDM and 2.2 PDM, 20 points**. The original requirements ask for at least ten entities, the four relationship types, accurate cardinalities, a MySQL-oriented PDM, reduced redundancy and suitable indexes. The role sheet gives B the 3NF target.

| Requirement | Delivered evidence |
| --- | --- |
| PowerDesigner modeling | Four editable native source files, saved and reopened in PowerDesigner 16.7.1.6488. |
| At least ten entities | User, Category, Product, Address, Order, Order Item, Payment, Favorite, Cart, Complaint and Notice. |
| 1:1, 1:N, N:1, N:N and participation | Selected LDM diagram 04 and [relationship matrix](relationships.md). |
| Logical-to-physical mapping | Exact types, identifiers, nullability/defaults, FK tuples/actions, checks, indexes, views and trigger audited against SQL. |
| Normalization | [Dependency analysis](normalization.md), selected 64-column design and frozen historical comparison. |
| MySQL-oriented design | Seven workload indexes, FK-supporting indexes, byte-exact address trigger and recorded plans. |
| English report contribution | [Word](database-design.docx), [PDF](database-design.pdf), [copyable text](report-section.md), dictionary, figures and primary-source research. |

C owns the integrated SQL and authentication module. D owns Product CRUD and the presentation; that CRUD module is merged in PR #8. E owns the nine SQL reports. A/group leader combines the report and final submission. The course requires CRUD for one entity; a full checkout/payment workflow is an optional extension. This B synchronization preserves the shared SQL, authentication/UI and other members' sources.

## 3. Handoff inventory

```text
models/member-b/normalization/OnlineShopping_3NF.ldm/.pdm  Current selected pair
models/member-b/OnlineShopping.ldm/.pdm                    Historical pair

docs/member-b/
  README.md                    Detailed current handoff
  deliverables.md              Exact paths and current integration status
  01_LDM.pdf / 02_PDM.pdf      Standalone selected model diagrams
  C-integration.md             Completed integration and remaining team handoff
  database-design.docx/.pdf    Editable report and rendered PDF
  report-section.md           Copyable English report contribution
  data-dictionary.md          All 64 current fields, types and keys
  relationships.md            Current min/max participation and FK matrix
  normalization.md            Dependencies and 3NF decision
  research.md                 Primary sources, decisions and limitations
  PR.md                       Synchronization PR description
  diagrams/                   14 PNG views and 14 vector EMF exports
  sql/normalized_schema_review.sql     Scratch copy of current contract
  sql/selected_explain_probes.sql      Current 3NF read-only probes
  sql/explain_probes.sql               Historical 67-column probes only
  evidence/                   Current native/model/document/MySQL records
  history/                    Frozen old input and dated old records

tools/member_b/                Builders, verifiers and dependency lists
```

For the final team submission, include the selected native pair and matching 3nf-* figures/report. Keep the historical pair explicitly labelled if included. Exclude `.local/`, `__pycache__/`, MySQL data directories, credentials, installers and PowerDesigner .pdb/.ldb backups. The group leader submits the combined team archive; this package supplies B's module.

PNG files are PowerDesigner diagram exports with outer whitespace trimmed. EMF files retain vectors for report/slides. They show the data model, not application execution screenshots. The trigger synchronization does not change the table/relationship layout, so the existing diagrams remain accurate.

## 4. Open and explain the models

Only teammates who edit native sources need PowerDesigner; others can review PNG/PDF/EMF files.

1. Use File > Open for the selected LDM/PDM.
2. Open diagram 01 for all tables and keys, 02 for commerce details and 03 for users/catalog.
3. In the LDM, use diagram 04 for 1:1, 1:N, N:1 and N:N.
4. Show Order-Payment properties: Order is the dominant end; Payment participation is optional.
5. In the PDM, expand Address > Triggers and inspect trg_address_immutable. The five string comparisons cast both operands AS BINARY.

The installed DBMS definition is labelled **MySQL 5.0** because that PowerDesigner resource is available. The runtime contract is **Oracle MySQL 8.0.31+**, verified with **8.0.46**. The label is not the running engine version. Use C's current shared SQL for application setup and B's review DDL for a new scratch database. An unchecked old-template DDL export is not the deployment contract.

## 5. Keys, cardinalities and normalization

Quote the reserved table name as `` `order` `` in SQL. The [dictionary](data-dictionary.md) and [relationship matrix](relationships.md) describe the integrated schema.

- **1:1:** each Payment has one Order; an Order has 0..1 Payment rows. UNIQUE(payment.order_id) sets the maximum. Pending orders can exist without a payment row.
- **1:N:** one User owns 0..N Addresses; every Address has one User.
- **N:1:** many Orders reference one Address; every Order has one Address.
- **N:N:** Order-Product resolves through Order Item, with quantity and historical unit_price on the association. Cart/Favorite resolve User-Product associations.

The earlier Order stored buyer_id despite address_id determining the owner. Complaint duplicated order_id and complainant_id derivable through its Order Item. The selected design removes these three redundant fields and three supporting composite superkeys. Mandatory parent paths reconstruct the removed ownership values without multiplying rows.

Order Item.unit_price is the checkout price, not the current Product price. Payment.amount records a payment event; the order total is derived from lines. Nullable UNIQUE email/transaction_ref values are not assumed to be relational candidate keys. See the [normalization analysis](normalization.md) and [research](research.md).

## 6. Byte-exact address history

The integrated BEFORE UPDATE trigger rejects changes to Address values and ownership. For recipient, phone, region, street and postal_code, it uses null-safe comparisons of CAST(... AS BINARY). The numeric IDs retain their null-safe comparisons.

The former B body could accept case/accent/trailing-space variants under utf8mb4_unicode_ci. C fixed this in PR #5; B now matches that approved body. See [C's correction record](../member-c/trigger-correction.md).

Insert a replacement address row for an edit, including edits to unused addresses. A no-op UPDATE succeeds. FKs restrict deletion of referenced rows; an unused address may be deleted. The guard reads old/new values of one row and does not query concurrently inserted orders.

Checkout must still verify that the chosen address belongs to the authenticated user. Complaint authorization follows its line to the order/address owner. A FK does not authenticate a web request. Gift shipping or an order buyer independent of address ownership requires a different design.

## 7. Indexes, checks and observed plans

| Current workload index | Intended use |
| --- | --- |
| idx_product_category_status_price | Category/status equalities followed by a price range/order. |
| idx_product_status_time | Listed-product browsing by publication time. |
| idx_product_title | Equality or left-anchored prefix search. |
| idx_order_address_time | Address-specific order history; join Address for buyer identity. |
| idx_order_status_time | Order status and time range. |
| idx_payment_status_time | Payment state and paid-time range. |
| idx_notice_time | Recent-notice ordering. |

InnoDB creates/reuses a suitable FK-supporting index; there is no additional idx_address_user declaration. Buyer history can require sorting across several addresses. Composite-index order follows the leftmost-prefix rule; a normal title index is not a general contains-search index. The [research note](research.md) links the supporting MySQL documentation.

The eight captured plans comprise seven historical-schema probes and the current normalized buyer-history join. Six historical probes chose the intended keys; the ten-row Notice table was scanned. The current history join used idx_order_address_time and Address primary-key lookups. These fixture observations are not production performance guarantees.

The current SQL keeps twelve named CHECK expressions; the native PDM groups equivalent expressions on seven tables and retains the names in comments. NOT NULL is tested separately because CHECK can accept UNKNOWN for NULL. Order totals, nonempty checkout, category acyclicity and cross-table stock/payment transitions remain application rules.

## 8. Environment and dependencies

| Activity | Requirement |
| --- | --- |
| Read reports/figures | PDF/image viewer; Word-compatible editor for DOCX. |
| Edit native models | Licensed PowerDesigner; 16.7.1.6488 verified. |
| Read-only model audit | Python 3.9+ and lxml; Python 3.12.16 used for this update. |
| Author reports/images | Authoring dependencies, Windows PowerDesigner COM, Word for PDF export. |
| Live database verification | Oracle MySQL server/client 8.0.31+ and a new owned instance directory. |
| Run the application | Follow [root setup](../../README.md) and [C setup](../member-c/setup.md). |

```powershell
python -m pip install -r tools/member_b/requirements.txt
# Image/report authoring and PDF inspection:
python -m pip install -r tools/member_b/requirements-authoring.txt
```

The pins are the versions used, not a claim that they are the newest packages. Do not infer the engine from XAMPP's control-panel label: inspect SELECT VERSION(), @@version_comment. MariaDB is outside the stated Oracle MySQL contract; this update does not claim MariaDB verification.

## 9. Verify without regenerating the models

Run from the team repository root:

```powershell
python -B -m unittest discover -s tools/member_b -p 'test_*.py' -v
python tools/member_b/verify_models.py audit
```

The model audit is read-only: it does not regenerate models, images or evidence. The 50 regressions retain the original seven contract checks and add quoted literals/escapes, unsupported DDL, invalid keys/FKs/types, immutable cache results, source changes with unchanged mtimes, native-object duplicates, failed file publication/rollback and PDF cache invalidation. Tests use owned temporary files under `.local/`.

Current models are compared directly with sql/online_shopping.sql. Historical models are compared with the pinned archive; no network or old Git revision is needed to obtain that input. Native evidence uses SHA-256 after CRLF-to-LF normalization, and changed files with stale native records are rejected. Python -O is refused. The standalone PDF [source/output record](evidence/diagram-pdfs.json) binds each page to its PNG and current native model.

To refresh evidence deliberately after native validation:

```powershell
python tools/member_b/verify_models.py audit --write-evidence
```

Records: [native reopening](evidence/native-model-check.json), [semantic audit](evidence/model-audit.json), [document checks](evidence/delivery-validation.json) and [live MySQL checks](evidence/optimization/validation.json).

The [2026-12-10 integration review](integration-review.md) records a separate 72-test run after including D's latest branch. It covers C's database/authentication suite and D's ten Product HTTP cases, including the unchanged E report comparison. It does not replace the dated 59-check modeling experiment or claim acceptance of optional checkout/payment features.

For this tooling version, use the newer [2026-12-12 evidence](tooling-hardening.md#verification): 77 integration tests, 50 B regressions and a separately recorded [59-check experiment](evidence/hardening/mysql/validation.json). The older records above remain dated history.

## 10. Repeat the live experiment

Replace these example binary/runtime paths. The instance directory must not exist; choose an ASCII path on Windows and an unused nondefault port.

```powershell
python tools/member_b/verify_optimization.py `
  --mysql-bin 'C:\Tools\mysql-8.0\bin' `
  --instance-root 'C:\Temp\member_b_sync_run_01' `
  --port 3337
```

The runner imports the frozen historical schema and C's current script, creates B's review schema and projects the current fixtures into it. It compares live definitions, retained data, ownership reconstruction, checks, FK/index rules, byte-exact address changes and all nine unchanged E reports. Omitted CURRENT_TIMESTAMP defaults are evaluated per import and excluded from cross-import value comparison.

The current run passed **59 checks**, preserved **137 rows**, matched E's complete headers/values/order and captured eight plans. It uses --no-monitor on Windows, verifies data-directory/UUID identity, stops only its owned process handle and checks port closure. Cleanup never reconnects as root for SQL SHUTDOWN. Runtime directories are retained outside the submission. Pre-identity and business-check failure cases also closed the owned ports and preserved prior successful evidence; these are [separate lifecycle checks](evidence/runner-cleanup-validation.json), not extra business checks.

The default evidence directory is evidence/optimization/; use --evidence-dir for a separate run. A failed run does not replace successful evidence. To inspect plans on an existing selected development database, use [selected_explain_probes.sql](sql/selected_explain_probes.sql); those statements are read-only EXPLAIN. Historical explain_probes.sql requires the archived 67-column schema.

## 11. Rebuild B's generated materials

Opening the delivered files does not require rebuilding. Authoring intentionally overwrites B's generated models, figures and report; retain edits first.

```powershell
./tools/member_b/rebuild_models.ps1 -Python python
# Render the updated Word contribution if Word is installed:
./tools/member_b/render_report.ps1
```

The pipeline builds the historical pair from its frozen source and the selected pair from the current SQL, corrects native FK aliases/orientation, creates both LDMs, exports/trims figures, writes audit evidence, exports the two standalone diagram PDFs and rebuilds supporting text/Word. Curated README/research/handoff notes are preserved. Render and inspect every final report/PDF page before delivery.

To regenerate only the standalone model PDFs after checking the native models and diagrams:

```powershell
python tools/member_b/export_diagram_pdfs.py
```

Each PDF keeps one diagram per page at its original pixel-to-point scale; large overview pages are intended for zooming. This does not rerun PowerDesigner or change the model files. The original PNG and EMF exports remain available.

An unchanged PDF export reuses output only after checking native-model evidence, SQL/model/image hashes, exporter configuration/code, fonts and the PDFs themselves. A changed or damaged input/output invalidates the cache. Parsed schemas are cached by complete normalized content and returned as independent copies; timestamp-only caching is not used.

Generated SQL, reports, model adjustments, PDF bundles and experiment records use staged file replacement. Ordinary I/O failures restore already-replaced bundle files; if a rollback itself fails, a recovery copy is retained and the command fails. This is not a power-loss transaction. New experiment records also hash their companion files so report generation rejects mixed or damaged evidence. PowerDesigner authoring refuses already-open B models in the connected instance to preserve unsaved work; close them before rebuilding. COM cleanup restores application settings on success and failure.

| Command | Mutation scope |
| --- | --- |
| verify_models.py audit | Read-only. |
| audit --write-evidence | Writes audit JSON. |
| schema_sql.py | Regenerates review DDL and current/historical probe files. |
| build_handoff.py | Regenerates report/dictionary/matrix; requires source-matched successful MySQL evidence. |
| export_diagram_pdfs.py | Writes the two selected diagram PDFs and their source/output hash record. |
| finalize_models.ps1 -ExportOnly -ModelsOnly | Saves/reopens native models and refreshes fingerprints without re-exporting unchanged diagrams. |
| repair / relink / beautify / selected_ldm / pad / trim | Authoring operations on B models/images. |
| verify_optimization.py | Mutates only a newly initialized owned MySQL instance; writes successful evidence after cleanup. |

## 12. Team handoff and troubleshooting

C's schema integration and D's Product CRUD are integrated. If the team adds optional checkout/complaint features, their authorization, address replacement and stock/payment transactions must follow the selected contract. E's merged reports already use the Address ownership path and passed the comparison. A/group leader should use the selected models, current 64-field dictionary and English contribution in the combined submission. See [completed integration/handoff](C-integration.md).

| Symptom | Action |
| --- | --- |
| Unexpected schema contract | Inspect the current SQL inventory; do not change counts to silence it. Current is 64/14/7/one trigger; history is 67/16/10/no trigger. |
| Frozen source changed | Restore the exact archived d10b6f0 SQL; current installation uses the root SQL. |
| Native evidence stale | Reopen/save/check the model, then refresh audit evidence. Do not edit hashes manually. |
| Address update returns SQLSTATE 45000 | Insert a replacement row; no-op updates remain allowed. |
| Scratch directory exists / port occupied | Use a fresh directory/free port. Do not remove unrelated data. |
| Missing team SQL in B-only ZIP | Integrate the B folders into the team repository before running the audit. |
| MySQL 5.0 shown by PowerDesigner | Installed template label; use actual engine evidence and the current SQL. |
| Extra attributes after LDM generation | Run the repair/relink authoring pipeline before publishing. |
| Unsupported schema statement/modifier | Use the documented team DDL form or extend its parser and regression cases; unrecognized DDL is never silently discarded. |
| B model already open in PowerDesigner | Save/close that model before authoring. The script preserves the open document and restores the interaction mode. |

The model experiment verifies B's models and review SQL; the dated integration review separately verifies the merged C/D functionality. Neither claims a production speedup, a retained-data migration, acceptance of optional checkout/payment features or completion of the combined report/presentation.
