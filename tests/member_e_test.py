"""SQL edge-case and HTTP security tests for Member E's nine shopping reports.

Reuses Member C's isolated MySQL/PHP harness. All SQL boundary tests run inside
rolled-back transactions and never mutate committed fixture state.
"""
from html.parser import HTMLParser
import os
from pathlib import Path
import unittest

from auth_http_test import Browser
from database_test import query
from test_environment import assert_http_target, assert_isolated, mysql_command, reset_rate_limits

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / 'sql' / 'member_e'
BASE = os.getenv('APP_URL', 'http://127.0.0.1:8088').rstrip('/')
REPORT_IDS = [
    '01_restock', '02_category_directory', '03_category_sales',
    '04_payment_timing', '05_large_orders', '06_alternatives',
    '07_shopping_sets', '08_receipt_lines', '09_category_buyers',
]


def run_report(slug: str, setup_sql: str = '') -> list[list[str]]:
    """Execute one Member E SQL file inside a rolled-back transaction."""
    sql = (SQL_DIR / f'{slug}.sql').read_text(encoding='utf-8').strip().rstrip(';')
    wrapped = f'START TRANSACTION;\n{setup_sql}\n{sql};\nROLLBACK;'
    out, _ = query(wrapped)
    if not out:
        return []
    return [line.split('\t') for line in out.splitlines()]


class TableParser(HTMLParser):
    """Extract first HTML table's header cells, body rows, and first <pre><code> text."""
    def __init__(self):
        super().__init__()
        self.headers, self.rows = [], []
        self._in_table = self._in_th = self._in_td = self._in_code = False
        self._done_table = False
        self._row, self._cell, self.code = [], [], []

    def handle_starttag(self, tag, attrs):
        if tag == 'table' and not self._done_table:
            self._in_table = True
        elif self._in_table and tag == 'tr':
            self._row = []
        elif self._in_table and tag == 'th':
            self._in_th, self._cell = True, []
        elif self._in_table and tag == 'td':
            self._in_td, self._cell = True, []
        elif tag == 'code':
            self._in_code = True

    def handle_endtag(self, tag):
        if tag == 'table' and self._in_table:
            self._in_table, self._done_table = False, True
        elif self._in_table and tag == 'th':
            self.headers.append(''.join(self._cell).strip())
            self._in_th = False
        elif self._in_table and tag == 'td':
            self._row.append(''.join(self._cell).strip())
            self._in_td = False
        elif self._in_table and tag == 'tr' and self._row:
            self.rows.append(self._row)
        elif tag == 'code':
            self._in_code = False

    def handle_data(self, data):
        if self._in_th or self._in_td:
            self._cell.append(data)
        elif self._in_code:
            self.code.append(data)


class MemberESqlEdgeCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert_isolated()

    def test_q1_restock_boundary_cutoff_and_unlisted_exclusion(self):
        rows = run_report(
            '01_restock',
            "INSERT INTO product(seller_id,category_id,sku,title,description,price,stock,status) VALUES "
            "(1,2,'EDGE-30','At Cutoff','d',10.00,30,1),"
            "(1,2,'EDGE-31','Above Cutoff','d',10.00,31,1),"
            "(1,2,'EDGE-00','Unlisted Zero','d',10.00,0,0);"
        )
        skus = [r[0] for r in rows]
        self.assertIn('EDGE-30', skus)
        self.assertNotIn('EDGE-31', skus)
        self.assertNotIn('EDGE-00', skus)
        self.assertEqual(rows[0][0], 'SPT-001')

    def test_q2_category_directory_excludes_frozen_seller_and_keeps_empty(self):
        rows = run_report(
            '02_category_directory',
            "INSERT INTO product(seller_id,category_id,sku,title,description,price,stock,status) VALUES "
            "(12,10,'FRZ-001','Frozen Seller Bag','d',50.00,5,1),"
            "(1,10,'UNL-001','Unlisted Bag','d',50.00,5,0);"
        )
        by_cat = {r[0]: (r[1], r[2]) for r in rows}
        self.assertEqual(by_cat['Travel'], ('NULL', '0'))
        self.assertEqual(by_cat['Accessories'], ('Electronics', '3'))

    def test_q3_category_sales_deduplicates_orders_and_excludes_single_order(self):
        # Computers only appears in order 3; adding a second Computers item to order 3 still counts as 1 order.
        rows = run_report(
            '03_category_sales',
            "INSERT INTO product(seller_id,category_id,sku,title,description,price,stock,status) "
            "VALUES (1,3,'COM-002','Desktop','d',2000.00,5,1);"
            "INSERT INTO order_item(order_id,product_id,quantity,unit_price) "
            "VALUES (3,LAST_INSERT_ID(),1,2000.00);"
        )
        cats = [r[0] for r in rows]
        self.assertNotIn('Computers', cats)

    def test_q4_payment_timing_excludes_upper_bound_and_negative_elapsed_time(self):
        rows = run_report(
            '04_payment_timing',
            # Boundary order at 2027-01-01 00:00:00 (must be excluded)
            "INSERT INTO `order`(address_id,status,order_time) VALUES (1,2,'2027-01-01 00:00:00');"
            "INSERT INTO payment(order_id,amount,method,status,transaction_ref,paid_time) "
            "VALUES (LAST_INSERT_ID(),50.00,'card','success','EDGE-JAN1','2027-01-01 00:01:00');"
            # Corrupt backdated payment paid_time < order_time (must be excluded by guard)
            "INSERT INTO `order`(address_id,status,order_time) VALUES (1,2,'2026-12-15 10:00:00');"
            "INSERT INTO payment(order_id,amount,method,status,transaction_ref,paid_time) "
            "VALUES (LAST_INSERT_ID(),50.00,'card','success','EDGE-NEG','2026-12-15 09:00:00');"
            # Paid order with no payment row (must be excluded)
            "INSERT INTO `order`(address_id,status,order_time) VALUES (1,1,'2026-12-20 10:00:00');"
        )
        self.assertEqual(rows, [
            ['2026-11', '8', '2026-11-01', '5.00'],
            ['2026-12', '1', '2026-12-01', '5.00'],
        ])

    def test_q5_large_orders_equal_amounts_and_cancelled_exclusion(self):
        # Pending/cancelled giant order must not distort the mean or appear in results.
        rows = run_report(
            '05_large_orders',
            "INSERT INTO `order`(address_id,status,order_time) VALUES (1,3,'2026-11-25 10:00:00');"
            "INSERT INTO order_item(order_id,product_id,quantity,unit_price) VALUES (LAST_INSERT_ID(),4,100,9999.00);"
        )
        self.assertEqual([r[0] for r in rows], ['3'])
        # When all qualifying orders have identical total, none strictly exceeds the mean.
        rows_eq = run_report(
            '05_large_orders',
            "UPDATE order_item SET quantity=1, unit_price=100.00;"
            "DELETE FROM complaint; DELETE FROM order_item WHERE order_item_id NOT IN "
            "(SELECT id FROM (SELECT MIN(order_item_id) AS id FROM order_item GROUP BY order_id) x);"
        )
        self.assertEqual(rows_eq, [])

    def test_q6_alternatives_ignores_equal_price_unlisted_and_zero_stock(self):
        rows = run_report(
            '06_alternatives',
            # Computers (cat 3) has Notebook Computer at 3999.00. Add equal-price, zero-stock cheaper, and unlisted cheaper.
            "INSERT INTO product(seller_id,category_id,sku,title,description,price,stock,status) VALUES "
            "(1,3,'COM-TIE','Equal Laptop','d',3999.00,10,1),"
            "(1,3,'COM-OOS','Sold Out Cheap','d',100.00,0,1),"
            "(1,3,'COM-UNL','Unlisted Cheap','d',100.00,10,0);"
        )
        skus = [r[0] for r in rows]
        self.assertNotIn('COM-001', skus)
        self.assertNotIn('COM-TIE', skus)

    def test_q7_shopping_sets_reflects_union_intersect_except(self):
        rows = run_report('07_shopping_sets')
        self.assertEqual(rows, [
            ['Either list', 'ACC-001', 'Wireless Mouse'],
            ['Either list', 'ACC-002', 'USB-C Cable'],
            ['Either list', 'ACC-003', 'Laptop Stand'],
            ['Both lists', 'ACC-001', 'Wireless Mouse'],
            ['Saved only', 'ACC-002', 'USB-C Cable'],
        ])

    def test_q8_receipt_lines_preserves_checkout_price_on_catalog_change(self):
        rows = run_report(
            '08_receipt_lines',
            "UPDATE product SET price=999.00 WHERE product_id=1;"
        )
        mouse_line = [r for r in rows if r[0] == '11' and r[1] == 'Wireless Mouse']
        self.assertEqual(len(mouse_line), 1)
        self.assertEqual(mouse_line[0][5], '95.00')
        self.assertEqual(mouse_line[0][6], '95.00')

    def test_q9_division_handles_empty_missing_repeated_pending_and_admin(self):
        # 1. Empty divisor category must return 0 buyers (no vacuous truth).
        rows_empty = run_report(
            '09_category_buyers',
            "UPDATE product SET category_id=10 WHERE category_id=2;"
        )
        self.assertEqual(rows_empty, [])

        # 2. Missing divisor category must return 0 buyers.
        rows_missing = run_report(
            '09_category_buyers',
            "UPDATE category SET name='Accessories_Renamed' WHERE name='Accessories';"
        )
        self.assertEqual(rows_missing, [])

        # 3. Repeated units of one product + pending/cancelled purchases cannot satisfy division.
        rows_fake = run_report(
            '09_category_buyers',
            # user2 (addr 3) already bought product 1 in order 11; buy product 1 again and product 2/3 in pending/cancelled orders.
            "INSERT INTO `order`(address_id,status) VALUES (3,2);"
            "INSERT INTO order_item(order_id,product_id,quantity,unit_price) VALUES (LAST_INSERT_ID(),1,5,99.90);"
            "INSERT INTO `order`(address_id,status) VALUES (3,0);"
            "INSERT INTO order_item(order_id,product_id,quantity,unit_price) VALUES (LAST_INSERT_ID(),2,1,49.90),(LAST_INSERT_ID(),3,1,129.00);"
            # Admin (user 1) buys all 3 Accessories in a completed order -> excluded by role='user'.
            "INSERT INTO address(user_id,recipient,phone,region,street,postal_code) VALUES (1,'Admin','13800000001','SZ','1 Rd','518000');"
            "INSERT INTO `order`(address_id,status) VALUES (LAST_INSERT_ID(),2);"
            "INSERT INTO order_item(order_id,product_id,quantity,unit_price) VALUES (LAST_INSERT_ID(),1,1,99.90),(LAST_INSERT_ID(),2,1,49.90),(LAST_INSERT_ID(),3,1,129.00);"
        )
        self.assertEqual(rows_fake, [['2', 'user1']])


class MemberEHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert_http_target(BASE)

    def setUp(self):
        reset_rate_limits()
        self.browser = Browser()

    def test_guest_redirected_and_customer_forbidden(self):
        _, url, _, _ = self.browser.request('queries.php')
        self.assertTrue(url.endswith('/index.php'))
        self.browser.login('user1', 'u1pass123')
        status, _, body, headers = self.browser.request('queries.php')
        self.assertEqual(status, 403)
        self.assertIn('text/plain', headers.get('Content-Type', ''))
        self.assertIn('administrator account is required', body)

    def test_disallowed_methods_and_invalid_query_params(self):
        self.browser.login('admin', 'admin123')
        for method in ('POST', 'PUT', 'DELETE', 'PATCH'):
            with self.subTest(method=method):
                status, _, _, headers = self.browser.request('queries.php', method=method)
                self.assertEqual(status, 405)
                self.assertEqual(headers.get('Allow'), 'GET, HEAD')
                self.assertIn('text/plain', headers.get('Content-Type', ''))
        status, _, _, _ = self.browser.request('queries.php', method='HEAD')
        self.assertEqual(status, 200)
        for bad in ('queries.php?q=missing', 'queries.php?q=../online_shopping', 'queries.php?q=', 'queries.php?q[]=01_restock'):
            with self.subTest(bad=bad):
                status, _, body, headers = self.browser.request(bad)
                self.assertEqual(status, 404)
                self.assertIn('text/plain', headers.get('Content-Type', ''))
                self.assertIn('Query not found', body)

    def test_all_nine_reports_match_mysql_cli_and_send_security_headers(self):
        self.browser.login('admin', 'admin123')
        for slug in REPORT_IDS:
            with self.subTest(slug=slug):
                status, _, html, headers = self.browser.request(f'queries.php?q={slug}')
                self.assertEqual(status, 200)
                self.assertIn("default-src 'self'", headers.get('Content-Security-Policy', ''))
                self.assertEqual(headers.get('Cache-Control'), 'no-store')
                self.assertIn(f'href="?q={slug}#report" aria-current="page"', html)
                parser = TableParser()
                parser.feed(html)
                # Compare HTML table against live MySQL CLI output (with column names).
                sql = (SQL_DIR / f'{slug}.sql').read_text(encoding='utf-8').strip()
                cmd = [p for p in mysql_command(os.environ['DB_NAME']) if p != '--skip-column-names']
                import subprocess
                res = subprocess.run(cmd, input=sql + '\n', text=True, capture_output=True, encoding='utf-8', check=True)
                cli_lines = [line.split('\t') for line in res.stdout.strip().splitlines()]
                self.assertEqual(parser.headers, cli_lines[0])
                self.assertEqual(parser.rows, cli_lines[1:])
                self.assertEqual(''.join(parser.code).strip(), sql)
                if slug == '02_category_directory':
                    self.assertIn('<em class="text-muted">NULL</em>', html)


if __name__ == '__main__':
    unittest.main(verbosity=2)
