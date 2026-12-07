# Adopt Member B 3NF models and document C schema integration

Select the normalized 11-entity design as B's final modeling contract. Its native LDM/PDM, field dictionary, cardinality matrix, report and figures agree on 64 columns and 14 FKs. The selected design removes three redundant ownership columns, relies on the supporting address-owner index and enforces immutable address values/ownership with one native update trigger.

The current 67-column pair remains a reference of the already-merged C SQL. This PR adds only B-owned files. C-integration.md lists the exact follow-up changes to the shared schema, fixtures, view, indexes, tests and documentation. C's user table/authentication field contract is unchanged. D/E can develop against the selected ownership paths.

Validation: four source files saved/reopened in PowerDesigner 16.7.1.6488; read-only semantic audit of both tracks, exact FK joins/actions, min/max participation, checks, indexes, views, trigger and native hashes. An isolated MySQL 8.0.46 run preserved 137 fixture rows, passed 24 checks and captured eight plans. The verified server was shut down and its port closure checked. Word/PDF material is rendered and visually inspected; body font is Times New Roman 10.5 pt. The authoring workflow, dependencies and primary MySQL/SAP/Microsoft sources are documented.

This is a modeling/design PR. Shared SQL deployment, C's integrated authentication regression, D's application/transaction implementation and E's graded query demonstration are follow-up work. No production performance claim or direct main-branch change is included.
