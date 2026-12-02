"""Run against a disposable MySQL instance containing sql/online_shopping.sql.

Uses the mysql command-line client, with no third-party Python dependencies.
Connection: MYSQL_BIN, DB_HOST, DB_PORT, DB_NAME, DB_USER, MYSQL_PWD. Never resets data.
"""
import os
import subprocess
import unittest
import uuid


def query(sql, database=True, success=True):
    args = [os.getenv('MYSQL_BIN', 'mysql'), '--protocol=TCP',
            '-h', os.getenv('DB_HOST', '127.0.0.1'),
            '-P', os.getenv('DB_PORT', '3306'), '-u', os.getenv('DB_USER', 'root'),
            '--default-character-set=utf8mb4', '--batch', '--skip-column-names']
    if database:
        args.append(os.getenv('DB_NAME','online_shopping'))
    result = subprocess.run(args, input=sql, text=True, capture_output=True, encoding='utf-8')
    if success and result.returncode:
        raise AssertionError(result.stderr.strip())
    if not success and not result.returncode:
        raise AssertionError('Invalid write was accepted: ' + sql)
    return result.stdout.strip(), result.stderr.strip()


class DatabaseTests(unittest.TestCase):
    def test_database_selection_honors_db_name(self):
        scratch='auth_db_probe_'+uuid.uuid4().hex[:12]
        original=os.environ.get('DB_NAME')
        query(f'CREATE DATABASE `{scratch}`; CREATE TABLE `{scratch}`.probe(value INT); '
              f'INSERT INTO `{scratch}`.probe VALUES(42);',database=False)
        try:
            os.environ['DB_NAME']=scratch
            actual,_=query('SELECT value FROM probe')
            self.assertEqual(actual,'42')
        finally:
            if original is None:
                os.environ.pop('DB_NAME',None)
            else:
                os.environ['DB_NAME']=original
            query(f'DROP DATABASE `{scratch}`',database=False)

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
        _, error = query("START TRANSACTION; INSERT INTO `order`(buyer_id,address_id,status) "
                         "VALUES(2,3,0); ROLLBACK;", success=False)
        self.assertIn('foreign key constraint fails', error)
        _, error = query("START TRANSACTION; INSERT INTO cart VALUES(99999,1,1,NOW()); ROLLBACK;",
                         success=False)
        self.assertIn('foreign key constraint fails', error)

    def test_checks_reject_invalid_price_stock_and_quantity(self):
        for sql in ['UPDATE product SET price=-1 WHERE product_id=1',
                    'UPDATE product SET stock=-1 WHERE product_id=1',
                    'UPDATE order_item SET quantity=0 WHERE order_item_id=1',
                    'UPDATE cart SET quantity=0 WHERE user_id=2 AND product_id=1',
                    'UPDATE user SET status=7 WHERE user_id=2']:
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
                SELECT 1 FROM `order` o JOIN order_item oi USING(order_id)
                WHERE o.buyer_id=u.user_id AND oi.product_id=p.product_id AND o.status IN(1,2)
            )) ORDER BY u.user_id''')
        self.assertIn('user1', buyers.splitlines())
        count, _ = query('SELECT COUNT(*) FROM category c JOIN category p ON c.parent_id=p.category_id')
        self.assertGreater(int(count), 0)
        count, _ = query('SELECT COUNT(*) FROM user u LEFT JOIN `order` o ON u.user_id=o.buyer_id '
                         'WHERE o.order_id IS NULL')
        self.assertGreater(int(count), 0)
        states, _ = query('SELECT COUNT(DISTINCT status) FROM `order`')
        self.assertEqual(states, '4')

    def test_historical_lines_prevent_product_deletion(self):
        _, error = query('START TRANSACTION; DELETE FROM product WHERE product_id=1; ROLLBACK;', success=False)
        self.assertIn('foreign key constraint fails', error)


if __name__ == '__main__':
    unittest.main(verbosity=2)
