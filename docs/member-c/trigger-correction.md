# Address trigger correction approved during C integration

Date: 2026-12-07, Asia/Shanghai. Target: Member B's trg_address_immutable.

## Reproduction and decision

C imported the unmodified B review DDL in an owned disposable schema. With recipient Alex Demo under utf8mb4_unicode_ci, UPDATE address SET recipient='ALEX DEMO' WHERE address_id=1 succeeded and stored the changed bytes:

```text
ALEX DEMO    414C45582044454D4F
```

The collation considers some case/accent/space variants equal. Therefore B's original null-safe comparison did not fully enforce its stated immutable-value rule. The user explicitly chose byte-exact comparisons rather than retaining the original body and documenting the limitation.

## Minimal implementation difference

For recipient, phone, region, street and postal_code, replace:

```sql
NEW.`recipient` <=> OLD.`recipient`
```

with:

```sql
CAST(NEW.`recipient` AS BINARY) <=> CAST(OLD.`recipient` AS BINARY)
```

The numeric identifier/owner comparisons, trigger timing, event, target and error message remain B's definitions. No column, type, collation, FK, UNIQUE, CHECK, index or view contract is changed by this correction.

The integration regression compares live C metadata with a separate live B review database and permits only these five known trigger-body substitutions. Additional actual UPDATE probes cover ordinary field/owner changes, case, accent and trailing-space variants, no-op updates and replacement insertion.

## B handoff

Synchronize this body in the selected PDM and review DDL before regenerating a combined schema. The B source files are preserved in this C change. This is an explicit approved difference, not a claim of byte-for-byte trigger identity.
