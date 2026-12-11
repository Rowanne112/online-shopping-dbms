# Historical inputs and records

These files document earlier stages. Current setup and model validation use [the shared 64-column SQL](../../../sql/online_shopping.sql) and the selected native pair.

- [2026-12-03 SQL](2026-12-03/online_shopping.sql) is the exact Git blob from team commit d10b6f0. Its LF-normalized SHA-256 is f3186c48465cf9c8350066a1fe46725741168d4ee9de934e67b638a483e33955. It has 67 columns/16 FKs and is frozen for checking the historical model pair and conversion regressions. It is not the current installation script.
- [2026-12-07 validation](2026-12-07/optimization-validation.json) records the original 24-check run before the byte-exact correction. Its original provenance/byte hash is preserved; it does not certify the current model files. Complete earlier figures/source/evidence are available at commit c19d825.
- [Original C integration plan](2026-12-07/C-integration-plan.md) records work that C completed through PR #5. The current [handoff](../C-integration.md) describes the integrated state.

Current native/model/MySQL/document evidence belongs in ../evidence/. Historical records are never edited to appear to be a new passing run.
