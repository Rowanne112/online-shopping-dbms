"""Run against a disposable MySQL instance containing sql/online_shopping.sql.

Uses the mysql command-line client, with no third-party Python dependencies.
Connection: MYSQL_BIN, DB_HOST, DB_PORT, DB_NAME, DB_USER, MYSQL_PWD. Never resets data.
"""
import os
import unittest
import re
from pathlib import Path

from test_environment import assert_isolated, probe_database, raw_mysql
from fixture_queries import QUERIES


def query(sql, database=True, success=True):
    assert_isolated()
    result = raw_mysql(sql, os.environ['DB_NAME'] if database else None)
    if success and result.returncode:
        raise AssertionError(result.stderr.strip())
    if not success and not result.returncode:
        raise AssertionError('Invalid write was accepted: ' + sql)
    return result.stdout.strip(), result.stderr.strip()


class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert_isolated()

    def test_database_selection_honors_db_name(self):
        original=os.environ.get('DB_NAME')
        with probe_database() as scratch:
            query(f'CREATE TABLE `{scratch}`.probe(value INT); '
                  f'INSERT INTO `{scratch}`.probe VALUES(42);',database=False)
            try:
                os.environ['DB_NAME']=scratch
                actual,_=query('SELECT value FROM probe')
                self.assertEqual(actual,'42')
            finally:
                os.environ['DB_NAME']=original

    def test_primary_keys_are_added_after_empty_create_phase(self):
        source=(Path(__file__).resolve().parents[1]/'sql/online_shopping.sql').read_text(encoding='utf-8')
        with probe_database() as scratch:
            source=source.replace('online_shopping',scratch)
            boundary=re.search(r'^ALTER TABLE ',source,re.M).start()
            query(source[:boundary],database=False)
            count,_=query("SELECT COUNT(*) FROM information_schema.table_constraints "
                          f"WHERE constraint_schema='{scratch}' AND constraint_type='PRIMARY KEY'")
            self.assertEqual(count,'0')
            query(f'USE `{scratch}`; '+source[boundary:],database=False)
            count,_=query("SELECT COUNT(*) FROM information_schema.table_constraints "
                          f"WHERE constraint_schema='{scratch}' AND constraint_type='PRIMARY KEY'")
            self.assertEqual(count,'11')
            count,_=query("SELECT COUNT(*) FROM information_schema.columns "
                          f"WHERE table_schema='{scratch}' AND extra LIKE '%auto_increment%'")
            self.assertEqual(count,'9')

    def test_all_nine_query_categories_have_meaningful_fixtures(self):
        actual={name:query(sql)[0] for name,sql in QUERIES.items()}
        self.assertEqual(actual['single_table'],'8')
        self.assertEqual(actual['inner_join'],'1\tAccessories\tadmin')
        self.assertIn('10',actual['outer_join'].splitlines())
        self.assertEqual(actual['self_join'],'2\n3')
        self.assertIn('2\t5\t326.80',actual['aggregate_group_order'].splitlines())
        self.assertEqual(actual['date_time'],'2026-12-01\t2026\t12')
        self.assertEqual(actual['subquery'],'4')
        self.assertEqual(actual['correlated_subquery'],'1\n3\n5\n8')
        self.assertEqual(actual['union'],'1\n2\n3')
        self.assertEqual(actual['intersect'],'1')
        self.assertEqual(actual['except'],'2')
        self.assertEqual(actual['multi_table_join'],'1\t2\n2\t2')
        self.assertEqual(actual['division'],'user1')

    def test_payment_is_optional_and_complaint_ownership_is_enforced(self):
        count,_=query('START TRANSACTION; INSERT INTO `order`(address_id) VALUES(1); '
                      'SELECT COUNT(*) FROM payment WHERE order_id=LAST_INSERT_ID(); ROLLBACK;')
        self.assertEqual(count,'0')
        # Ownership is reconstructed; request authorization belongs to D.
        ownership,_=query('SELECT oi.order_id,a.user_id FROM order_item oi '
                          'JOIN `order` o USING(order_id) JOIN address a USING(address_id) WHERE order_item_id=1')
        self.assertEqual(ownership,'1\t2')
        _,error=query("START TRANSACTION; INSERT INTO complaint(order_item_id,category,reason) "
                      "VALUES(99999,'other','Ownership probe'); ROLLBACK;",success=False)
        self.assertIn('foreign key constraint fails',error)

    def test_orders_do_not_precede_product_availability(self):
        count,_=query('SELECT COUNT(*) FROM `order` o JOIN order_item oi USING(order_id) '
                      'JOIN product p USING(product_id) WHERE o.order_time < p.post_time')
        self.assertEqual(count,'0')

    def test_schema_and_all_tables_have_ten_rows(self):
        actual, _ = query("SELECT table_name FROM information_schema.tables WHERE "
                          "table_schema=DATABASE() AND table_type='BASE TABLE' ORDER BY table_name")
        tables = ['address', 'cart', 'category', 'complaint', 'favorite', 'notice',
                  'order', 'order_item', 'payment', 'product', 'user']
        self.assertEqual(actual.splitlines(), tables)
        for table in tables:
            with self.subTest(table=table):
                count, _ = query(f'SELECT COUNT(*) FROM `{table}`')
                self.assertGreaterEqual(int(count), 10)

    def test_multi_product_order_and_totals(self):
        count, _ = query('SELECT COUNT(*) FROM order_item WHERE order_id=1')
        self.assertGreaterEqual(int(count), 2)
        total, _ = query('SELECT amount FROM v_order_summary WHERE order_id=1')
        self.assertEqual(total, '149.80')
        mismatch, _ = query("SELECT COUNT(*) FROM payment p JOIN v_order_summary o USING(order_id) "
                            "WHERE p.amount <> o.amount")
        self.assertEqual(mismatch, '0')

    def test_foreign_key_and_address_ownership(self):
        _, error = query("START TRANSACTION; INSERT INTO `order`(address_id,status) "
                         "VALUES(99999,0); ROLLBACK;", success=False)
        self.assertIn('foreign key constraint fails', error)
        _, error = query("START TRANSACTION; INSERT INTO cart VALUES(99999,1,1,NOW()); ROLLBACK;",
                         success=False)
        self.assertIn('foreign key constraint fails', error)

    def test_checks_reject_invalid_price_stock_and_quantity(self):
        for sql in ['UPDATE product SET price=-1 WHERE product_id=1',
                    'UPDATE product SET stock=-1 WHERE product_id=1',
                    'UPDATE order_item SET quantity=0 WHERE order_item_id=1',
                    'UPDATE cart SET quantity=0 WHERE user_id=2 AND product_id=1',
                    'UPDATE user SET status=7 WHERE user_id=2',
                    'UPDATE product SET status=7 WHERE product_id=1',
                    'UPDATE `order` SET status=7 WHERE order_id=1',
                    'UPDATE order_item SET unit_price=0 WHERE order_item_id=1',
                    'UPDATE payment SET amount=0 WHERE order_id=1',
                    "UPDATE payment SET transaction_ref=NULL WHERE order_id=1",
                    'UPDATE complaint SET status=7 WHERE complaint_id=1',
                    'UPDATE complaint SET handle_time=NULL WHERE complaint_id=1']:
            with self.subTest(sql=sql):
                _, error = query('START TRANSACTION; ' + sql + '; ROLLBACK;', success=False)
                self.assertIn('Check constraint', error)

    def test_unique_payment_and_order_lines(self):
        for sql in ["INSERT INTO payment(order_id,amount,method,status) VALUES(1,149.80,'card','pending')",
                    'INSERT INTO order_item(order_id,product_id,quantity,unit_price) VALUES(1,1,1,99.90)']:
            _, error = query('START TRANSACTION; ' + sql + '; ROLLBACK;', success=False)
            self.assertIn('Duplicate entry', error)

    def test_query_fixtures_include_division_self_join_and_outer_join(self):
        buyers, _ = query('''SELECT u.username FROM user u WHERE NOT EXISTS (
            SELECT 1 FROM product p WHERE p.category_id=2 AND NOT EXISTS (
                SELECT 1 FROM `order` o JOIN address a USING(address_id) JOIN order_item oi USING(order_id)
                WHERE a.user_id=u.user_id AND oi.product_id=p.product_id AND o.status IN(1,2)
            )) ORDER BY u.user_id''')
        self.assertIn('user1', buyers.splitlines())
        count, _ = query('SELECT COUNT(*) FROM category c JOIN category p ON c.parent_id=p.category_id')
        self.assertGreater(int(count), 0)
        count, _ = query('SELECT COUNT(*) FROM user u LEFT JOIN v_order_summary o ON u.user_id=o.buyer_id '
                         'WHERE o.order_id IS NULL')
        self.assertGreater(int(count), 0)
        states, _ = query('SELECT COUNT(DISTINCT status) FROM `order`')
        self.assertEqual(states, '4')

    def test_historical_lines_prevent_product_deletion(self):
        _, error = query('START TRANSACTION; DELETE FROM product WHERE product_id=1; ROLLBACK;', success=False)
        self.assertIn('foreign key constraint fails', error)


if __name__ == '__main__':
    unittest.main(verbosity=2)
