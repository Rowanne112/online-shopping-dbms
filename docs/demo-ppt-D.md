# DBMS Online Shopping Platform — Demo Deck Outline (Member D)

> Working outline. Planned tense. Items that belong to other members stay `[TBC]`.
> No fabricated screenshots, query result tables, or performance numbers.
> Planned length: 10 slides. Speaker: D (Product module).

---

## Slide 1 — Title

**Online Shopping Platform — Database System Course Project**

- Team: Members A / B / C / D / E (role codes only)
- Presenter: D (group leader, Product CRUD)
- Course: Database Systems, Shenzhen University `[TBC: official course title / semester / section]`
- Submission date: `[TBC]`

Visual plan: title only. No student numbers or real names.

---

## Slide 2 — Requirements and scope

**What the project is required to show**

- A normalized relational schema for an online shopping platform (≥10 entities, four relationship kinds).
- A web module that performs real Product create / read / update / delete against that schema.
- Nine SQL demonstration categories owned by E. `[TBC: A confirms the rubric list]`

**Scope of this talk**

- This deck walks through the **product** entity and the pages that mutate it.
- Modelling figures, the nine query screens, and the written report are summarized only as pointers to B, E and A. `[TBC]`

---

## Slide 3 — Team and responsibilities

| Member | Responsibility | This talk |
|---|---|---|
| A | Requirements and final report | `[TBC]` |
| B | LDM / PDM (selected 3NF) | `[TBC: insert B's approved figures, do not redraw]` |
| C | `sql/online_shopping.sql` and the user module | Schema already merged; login is reused |
| D (speaker) | Product CRUD and this demo | Code + draft deck |
| E | Nine SQL demonstrations | `[TBC: insert E's screenshots, do not invent them]` |

Narration: each member owns separate files; D does not edit C's install script or E's query files.

---

## Slide 4 — Modelling (Product in the selected 3NF)

**Canonical table (from C's script, matching B's selected 3NF)**

- `product(product_id, seller_id, category_id, sku, title, description, specification, price, stock, status, post_time)`
- Constraints: unique SKU, `price > 0`, `stock >= 0`, `status IN (0,1)` (listed / unlisted).
- `order_item` makes Order–Product N:N. Favorites and cart also reference `product_id`.
- Buyer identity on an order is derived through Address, not a `buyer_id` column. `[TBC: B's LDM/PDM screenshot goes here]`

**What this slide will not do**

- It will not substitute a hand-drawn ERD for B's models.
- It will not claim a performance number for any index.

---

## Slide 5 — Product module (functions)

**Files**

- `web/product.php` — `list` / `add` / `edit` / `delete`
- `web/includes/product_functions.php` — prepared statements only
- `web/css/product.css` — layout on C's existing visual language

**Rules the demo will point at**

- Sign-in is C's `index.php`; Product reuses `auth_check.php`, CSRF tokens and `escape_html()`.
- A seller may change only their own rows; an administrator may list every status.
- Deletes inspect `order_item`, `favorite` and `cart` first and return English text instead of a raw SQL error.

---

## Slide 6 — Live demonstration structure

Planned walkthrough (local PHP + the imported `online_shopping` schema):

1. Sign in with a course demo account. `[TBC: which account the lab machine will use]`
2. Open `product.php` — listed catalogue, English chrome.
3. Filter by title and by category.
4. Add a product (SKU, title, description, specification, price, stock, status).
5. Edit the new row.
6. Delete the new row (success notice).
7. Attempt to delete a seed product that already appears on an order line — blocked in English.
8. Sign in as another customer and show the ownership denial.

No invented row counts or timings will be read aloud. `[TBC: screenshot slots after the live pass]`

---

## Slide 7 — Integrity and security

- `mysqli` prepared statements for every Product filter and mutation.
- CSRF on POST add / edit / delete; GET never deletes.
- Server-side ownership checks in addition to hidden buttons.
- Duplicate SKU and CHECK failures are mapped to English sentences.
- Historical `order_item` rows keep a sold product from disappearing, which preserves E's receipt-style queries. `[TBC: one E screenshot if E supplies it]`

---

## Slide 8 — Challenges and remaining work

**Challenges**

- The December 1 draft still spoke `item_id`, Chinese `condition` ENUM and status `Sold=2`. This revision follows `product` / `order_item` instead.
- Favorite and cart cascade in SQL; the page still refuses those deletes so the operator sees why.
- `home.php` / `admin.php` remain historical and are intercepted by C until they are ported.

**Not claimed as done**

- Checkout, stock decrement, and complaint flows from C's handoff. `[TBC]`
- Soft-delete policy if the team later prefers `status=0` over a physical delete. `[TBC]`

---

## Slide 9 — Role of D

- Owns Product CRUD against the selected 3NF table, not the campus-trade `item` table.
- Leaves C's `db_functions.php` and install script untouched.
- Supplies this English outline and a draft PPT whose missing pieces are marked `[TBC]`.
- Runs Product HTTP tests inside C's owned-instance harness rather than a shared server.

---

## Slide 10 — Integration status and questions

- Import C's script: done on the team `main` branch.
- Product page aligned to `product`: this branch.
- B's figures in the talk: `[TBC]`
- E's nine query screens: `[TBC]`
- A's report wording and slide order: `[TBC]`
- Combined live demo on the submission machine: `[TBC]`

Closing line: "Product CRUD is ready to demonstrate against the selected schema; modelling art and the nine query screens will be dropped in from B and E without rewriting their files."

---

### Honesty note

Do not replace a `[TBC]` with an assumed screenshot, a made-up latency, or a claim that the PPT is finished.
