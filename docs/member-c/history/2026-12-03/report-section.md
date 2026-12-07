# Database implementation and user management

## Database implementation

The Online Shopping Platform extends an existing campus-trade course scaffold into a shopping database with eleven relational entities: User, Category, Product, Address, Order, Order Item, Payment, Favorite, Cart, Complaint and Notice. The schema is implemented manually in MySQL using InnoDB and utf8mb4. CREATE TABLE statements first define the columns without primary keys or generated identifiers. ALTER TABLE statements add all eleven primary keys, then enable the nine AUTO_INCREMENT columns, then define unique keys, foreign keys and domain constraints, and CREATE INDEX statements support browsing and reporting access paths.

The previous single-product order structure was replaced by separate order headers and order lines. Order Item resolves the many-to-many relationship between orders and products, allowing one order to contain several products. Each line retains the unit price at purchase time. Order totals are calculated from line quantities and historical prices through a view, so later catalog price changes do not change the recorded purchase prices. Shipping addresses belong to users, and a composite foreign key prevents an order from referencing another customer's address. Payment uses a unique order foreign key, permitting at most one simulated payment record per order.

Primary keys, unique keys, foreign keys and CHECK constraints protect entity identity and valid values. They reject duplicate usernames, invalid order references, negative prices, negative stock and zero line quantities. Historical order lines restrict deletion of referenced products. The schema also supports a category self-reference, user-to-address one-to-many, order-to-user many-to-one and conceptual order-to-product many-to-many relationships. The payment relationship is one-to-zero-or-one at the physical level; the checkout workflow should create a pending payment together with each order.

Fictional sample records cover all eleven tables, with at least ten rows per table. The data includes multiple order states, multi-product orders, customers with no orders, empty categories, a category hierarchy and overlapping carts and favorites. A customer who purchased every product in one category supports division-query demonstrations. These fixtures provide a common starting point for the modeling, Product CRUD and complex-query modules.

Order and Complaint deliberately preserve redundant attributes for the existing team interface. In Order, address_id determines buyer_id under the ownership rule. In Complaint, order_item_id determines order_id, which determines complainant_id. These determinants are not superkeys of the corresponding relations; therefore the two relations are not strictly in 3NF. Composite foreign keys prevent inconsistent copies but do not remove those dependencies. The team must approve either the documented exceptions or a coordinated decomposition before claiming a fully 3NF physical model.

## User management architecture

The team requires MySQL 8.0.31+ consistently for the schema and native set-operation fixtures. The user module uses PHP with mysqli prepared statements and an English interface built with HTML, CSS, JavaScript and locally bundled Bootstrap. Shared files separate database configuration, session handling, registration/authentication and access checks. The public page provides registration and login. Successful login opens a protected account page, while logout clears the session and browser cookie.

Registration validates the username, password confirmation, strict phone format and optional email address on the server. Password length is at least eight Unicode code points and at most 72 UTF-8 bytes, consistently checked in JavaScript and PHP; null characters and malformed field shapes are rejected. Phone syntax is 7-15 digits, optionally prefixed by +, beginning with a nonzero digit and containing no separators. The server always assigns the ordinary customer role. Passwords are stored as salted hashes produced by PHP password_hash and checked using password_verify. Prepared statements prevent credentials from being interpreted as SQL, and output escaping prevents submitted text from being rendered as executable HTML. Database errors use a generic English service message.

The application uses cookie-only sessions with HttpOnly and SameSite attributes, rotates the session identifier after login and expires sessions after thirty minutes of inactivity. The Secure cookie flag is enabled under HTTPS. Protected requests recheck account status and role in the database, so freezing an account revokes an existing authenticated session. Registration, login and logout require CSRF tokens; GET logout displays a confirmation rather than changing session state. HTTPS is required when deploying beyond the local demonstration. Cross-session file-backed throttling limits repeated failed sign-ins and returns 429 with Retry-After; corrupt/unavailable protection state fails closed. Database credentials are explicit rather than defaulting to root with an empty password. Public demonstration passwords require explicit demo mode and remain disabled in production after password rehashing.

## Validation and integration

An isolated MySQL 8.0.46 instance and PHP 8.4.28 server were used for actual SQL and HTTP checks. Database tests exercised table counts, seed coverage, order totals and rejected invalid writes. User tests exercised registration, duplicate identifiers, bad credentials, injection attempts, malformed fields, CSRF rejection, role handling, session rotation, idle expiration, frozen-account revocation, database-error responses and logout-cookie replay. The original 24-test baseline was rerun before the audit. The final fresh-instance suite passed all 54 checks with no skips, including a row-lock password-rotation race and concurrent rate-limit settlement. Exact commands and raw results are recorded in validation.md. Mutating tests require a generated manifest/token, owned loopback MySQL instance, server UUID/data-directory match and disposable schema names; they refuse shared database targets.

Desktop and mobile layouts were inspected in a real browser. Fresh evidence records successful registration, login with a 72-byte Unicode password and interception after logout. Database screenshots display recorded genuine MySQL client output; complete unedited transcripts are attached. The screenshot set shows the sign-in form, registration form, authenticated profile, sign-out confirmation and mobile forms. Product CRUD and the complex-query demo remain separate assigned modules. Temporary route protection prevents the preserved campus-trade pages from executing incompatible queries until the Product module is integrated.

## Earlier reference figure captions

1. English sign-in page (`01-sign-in.jpg`).
2. Registration form with account and contact fields (`02-register.jpg`).
3. Authenticated customer account page (`03-account.jpg`).
4. Sign-out confirmation page (`04-sign-out.jpg`).
5. Mobile sign-in layout (`05-mobile-sign-in.jpg`).
6. Mobile registration layout (`06-mobile-register.jpg`).

Final audit figure captions 7-16 and the distinction from earlier reference screenshots are listed in screenshots/README.md.
