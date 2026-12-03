# Screenshot evidence index

The original screenshots 01-06 are preserved unchanged as earlier reference. Final audit captures 07-16 are real browser screenshots saved without compositing or image editing. UI captures use the final owned test service; database captures display recorded actual MySQL CLI output. They are not native Workbench/terminal screenshots.

| File | Evidence |
| --- | --- |
| 07-final-sign-in.jpg | Final English desktop sign-in form |
| 08-registration-success.jpg | Successful registration of a new customer |
| 09-new-account-login.jpg | That new customer's authenticated profile |
| 10-logout-access-intercept.jpg | account.php requested after logout; browser landed on sign-in |
| 11-final-mobile-sign-in.jpg | Final mobile sign-in layout |
| 12-final-mobile-register.jpg | Final mobile registration and validation hints |
| 13-mysql-counts.jpg | Actual MySQL version, isolated schema and all eleven seed counts |
| 14-mysql-structure.jpg | Actual DESCRIBE output for User, Order, Order Item and Payment |
| 15-mysql-import.jpg | Labelled first 70 lines of actual successful MySQL import; full transcript in ../evidence/mysql-import-complete.txt |
| 16-mysql-primary-keys.jpg | Actual eleven primary keys and nine generated identifiers |

The browser created audit_new_customer only after the recorded seed-count query; it is not part of the 137 seed rows. The mobile content and viewport both measured 375 CSS pixels with no horizontal overflow, and the viewport override was reset. The observed Unicode-short-password rejection, registration success, login and logout redirect are described in ../validation.md. Complete table/index/view metadata and fixture results are attached under ../evidence/.
