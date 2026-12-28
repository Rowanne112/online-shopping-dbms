# Online Shopping Platform — Requirements

Member A · luojianheng · ce4a4a0

A visitor needs an account to manage products. An active customer acts as a seller for their own listings. An administrator can manage the wider catalog and inspect reports that combine records from several customers.

ID|Required behavior|Observable acceptance criterion
---|---|---
R1|Register and authenticate|A valid new account reaches Your account. A frozen account cannot sign in. After sign-out a protected page requires authentication again.
R2|Find a product|Filter by title and category. An administrator selecting all statuses can also find the unlisted Skipping Rope.
R3|Maintain listings|Create a fresh SKU, change its stock and reload. The saved quantity persists. Another customer cannot edit the listing.
R4|Protect related records|Delete an unused test listing. Attempting to remove product 1 must leave the product and its references intact.
R5|Preserve purchase history|Derive the buyer from the order address. Reject a case-only address change. Show 95.00 for the mouse on order 11.
R6|Restrict analytics|Only administrators can open Reports. On fresh data, all nine outputs match the saved headers, rows and ordering.

## Data and quality requirements

A product must have a seller, category and unique SKU. Its price must be positive, stock cannot be negative, and status must be listed or unlisted. A user can have only one cart row and one favorite per product.

The model must distinguish order lines from orders and allow an order to await payment. Include at least ten fictional records per table and cover boundary cases such as zero stock, an empty category and repeated lines in one category.

Use English feedback on desktop and mobile. Validate inputs on the server, check permissions on each protected request and keep database errors and credentials out of the interface. Run destructive tests only on an isolated database.

See sections 04–06 of the combined report for scenarios and evidence. Checkout, real payments and complaint submission are outside the web demonstration.
