# Screenshot evidence and version index

Screenshots 01-16 remain byte-for-byte unchanged from the December 3 delivery. They describe the earlier UI/schema run and are historical reference, not evidence of the selected 64-column schema. Its old raw metadata/acceptance is retained under ../history/2026-12-03/.

## Current selected-schema run: 2026-12-07

| File | Actual evidence |
| --- | --- |
| 17-3nf-mysql-inventory.jpg | Actual MySQL version/schema and 11 tables, 64 columns, 14 FKs, 11 PKs, 7 UNIQUEs, 12 CHECKs, 7 workload indexes, 2 views, 1 trigger |
| 18-3nf-mysql-ownership.jpg | Actual User/Order/Order Item/Payment descriptions; Order has four columns and no stored buyer_id |
| 19-3nf-address-trigger.jpg | Actual installed byte-exact trigger and all derived order/complaint ownership pairs |
| 20-3nf-registration-success.jpg | Successful registration of c3nf_browser_20261207 |
| 21-3nf-new-account-login.jpg | That customer's real authenticated desktop profile |
| 22-3nf-logout-intercept.jpg | account.php requested after logout; sign-in is shown |
| 23-3nf-mobile-register.jpg | Current mobile registration layout |
| 24-3nf-existing-e-report.jpg | E's unchanged Receipt lines page on the selected schema, showing four correct rows |

All current captures are actual browser screenshots, without compositing or image editing. MySQL images display genuine recorded CLI transcripts in a browser; they are not native Workbench/terminal screenshots. Complete import/metadata/output is under ../evidence/.

The runtime browser account was created after the seed-count export and is not part of the 137 fixture rows. Desktop measured 1265 CSS pixels and mobile 375, with content width matching each viewport. The temporary override was reset and test tabs were closed.
