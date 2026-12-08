# Synchronize Member B models and tools with the integrated 3NF schema

After C's PR #5, the shared SQL has 64 columns/14 FKs, while B's parser still required the former 67/16 contract and its trigger could accept collation-equivalent address edits. Update the selected PDM and trigger factory to the approved five byte-exact comparisons, and make the current SQL the direct input for audits/generation.

Freeze the d10b6f0 SQL separately for the historical model pair. Normalization is idempotent, includes the current trigger, and rejects duplicate declarations. Rebuilding historical/selected models no longer depends on one mutable SQL file serving both roles. Windows validation uses an owned --no-monitor server process and checks closure without root SQL SHUTDOWN.

Update the detailed README, completed C handoff, dictionary, relationship/normalization text, Word/PDF contribution and current evidence. Historical records remain dated. No shared SQL, authentication/UI, E query source or C test source is changed.

Validation: seven contract regressions; read-only native semantic audit; 59 isolated MySQL 8.0.46 checks comparing current/review metadata and 137 rows; all nine unchanged E reports match their published output. The selected model remains 11 tables/64 columns/14 FKs. Native files are saved/reopened, the report is rendered and every page is inspected, and the authoring workflow is checked on an isolated checkout before publication.

This PR maintains B's deliverables. Whole-application checkout/stock/payment acceptance and combined team submission remain with their assigned owners.
