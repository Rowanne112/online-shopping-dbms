"""Acceptance of B's selected schema and unchanged team query results.

Every SQL operation uses C's owned-instance guard. The B review database is
created only inside a generated disposable probe namespace.
"""
import os
from pathlib import Path
import re
import subprocess
import unittest

from database_test import query
from test_environment import assert_isolated, mysql_command, probe_database

ROOT = Path(__file__).resolve().parents[1]


class NormalizationTests(unittest.TestCase):
    def test_selected_inventory_and_removed_columns(self):
        counts, _ = query("""SELECT
          (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() AND table_type='BASE TABLE'),
          (SELECT COUNT(*) FROM information_schema.columns c JOIN information_schema.tables t USING(table_schema,table_name)
             WHERE c.table_schema=DATABASE() AND t.table_type='BASE TABLE'),
          (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_schema=DATABASE() AND constraint_type='FOREIGN KEY'),
          (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_schema=DATABASE() AND constraint_type='PRIMARY KEY'),
          (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_schema=DATABASE() AND constraint_type='UNIQUE'),
          (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_schema=DATABASE() AND constraint_type='CHECK'),
          (SELECT COUNT(DISTINCT table_name,index_name) FROM information_schema.statistics WHERE table_schema=DATABASE() AND LEFT(index_name,4)='idx_'),
          (SELECT COUNT(*) FROM information_schema.views WHERE table_schema=DATABASE()),
          (SELECT COUNT(*) FROM information_schema.triggers WHERE trigger_schema=DATABASE()),
          (SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND extra LIKE '%auto_increment%')""")
        self.assertEqual(counts, '11\t64\t14\t11\t7\t12\t7\t2\t1\t9')
        removed, _ = query("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() "
                           "AND ((table_name='order' AND column_name='buyer_id') OR "
                           "(table_name='complaint' AND column_name IN('order_id','complainant_id')))")
        self.assertEqual(removed, '0')

    def test_live_definitions_match_member_b_review_database(self):
        source = (ROOT/'docs/member-b/sql/normalized_schema_review.sql').read_text(encoding='utf-8')
        with probe_database() as scratch:
            source = source.replace('member_b_normalized_review', scratch)
            source = re.sub(r'CREATE DATABASE `[^`]+`[^;]+;',
                            f'ALTER DATABASE `{scratch}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;', source, count=1)
            query(source, database=False)
            templates = [
                "SELECT JSON_ARRAY(c.table_name,c.column_name,c.ordinal_position,c.column_type,c.is_nullable,c.column_default,c.extra,c.collation_name) "
                "FROM information_schema.columns c JOIN information_schema.tables t USING(table_schema,table_name) "
                "WHERE c.table_schema='{db}' AND t.table_type='BASE TABLE' ORDER BY c.table_name,c.ordinal_position",
                "SELECT JSON_ARRAY(k.table_name,k.constraint_name,k.column_name,k.ordinal_position,k.referenced_table_name,k.referenced_column_name,r.update_rule,r.delete_rule) "
                "FROM information_schema.key_column_usage k LEFT JOIN information_schema.referential_constraints r "
                "ON r.constraint_schema=k.constraint_schema AND r.constraint_name=k.constraint_name "
                "WHERE k.constraint_schema='{db}' ORDER BY k.table_name,k.constraint_name,k.ordinal_position",
                "SELECT JSON_ARRAY(constraint_name,check_clause) FROM information_schema.check_constraints "
                "WHERE constraint_schema='{db}' ORDER BY constraint_name",
                "SELECT JSON_ARRAY(table_name,index_name,seq_in_index,column_name,non_unique) FROM information_schema.statistics "
                "WHERE table_schema='{db}' AND LEFT(index_name,4)='idx_' ORDER BY table_name,index_name,seq_in_index",
                "SELECT JSON_ARRAY(trigger_name,event_manipulation,event_object_table,action_timing,action_statement) "
                "FROM information_schema.triggers WHERE trigger_schema='{db}' ORDER BY trigger_name",
            ]
            for template in templates:
                with self.subTest(metadata=template.split('FROM')[1].split()[0]):
                    actual = query(template.format(db=os.environ['DB_NAME']))[0]
                    expected = query(template.format(db=scratch))[0]
                    if 'information_schema.triggers' in template:
                        # Approved by the user: strengthen only B's five string
                        # comparisons against case/accent/PAD SPACE equivalence.
                        for column in ['recipient', 'phone', 'region', 'street', 'postal_code']:
                            expected = expected.replace(f'NEW.`{column}` <=> OLD.`{column}`',
                                f'CAST(NEW.`{column}` AS BINARY) <=> CAST(OLD.`{column}` AS BINARY)')
                    self.assertEqual(actual, expected)

    def test_all_seed_rows_and_ownership_paths_are_preserved(self):
        expected_counts = dict(user=12, category=10, product=12, address=11, order=12,
                               order_item=24, payment=12, favorite=12, cart=12, complaint=10, notice=10)
        for table, expected in expected_counts.items():
            self.assertEqual(query(f'SELECT COUNT(*) FROM `{table}`')[0], str(expected), table)
        self.assertEqual(sum(expected_counts.values()), 137)
        buyers = query('SELECT o.order_id,a.user_id FROM `order` o JOIN address a USING(address_id) ORDER BY o.order_id')[0]
        self.assertEqual(buyers, '\n'.join(f'{i}\t{buyer}' for i,buyer in enumerate([2,2,3,4,5,6,7,8,9,10,3,4],1)))
        complaints = query('SELECT c.complaint_id,oi.order_id,a.user_id FROM complaint c '
                           'JOIN order_item oi USING(order_item_id) JOIN `order` o ON o.order_id=oi.order_id '
                           'JOIN address a USING(address_id) ORDER BY c.complaint_id')[0]
        expected = [(1,2),(1,2),(3,3),(3,3),(7,7),(7,7),(9,9),(9,9),(11,3),(12,4)]
        self.assertEqual(complaints, '\n'.join(f'{i}\t{order}\t{buyer}' for i,(order,buyer) in enumerate(expected,1)))
        mismatch = query('SELECT COUNT(*) FROM v_order_summary v JOIN `order` o USING(order_id) '
                         'JOIN address a ON a.address_id=o.address_id WHERE v.buyer_id<>a.user_id')[0]
        self.assertEqual(mismatch, '0')

    def test_address_updates_are_rejected_and_no_op_is_allowed(self):
        changes = dict(address_id='99999', user_id='3', recipient="'Changed recipient'", phone="'123456789'",
                       region="'Changed region'", street="'Changed street'", postal_code="'123456'")
        for column, value in changes.items():
            for address in [1, 11]:  # Referenced and unused fixture addresses.
                with self.subTest(column=column, address=address):
                    _, error = query(f'START TRANSACTION; UPDATE address SET {column}={value} '
                                     f'WHERE address_id={address}; ROLLBACK;', success=False)
                    self.assertIn('Address rows are immutable', error)
        result, _ = query('START TRANSACTION; UPDATE address SET address_id=address_id,user_id=user_id,'
                          'recipient=recipient,phone=phone,region=region,street=street,postal_code=postal_code '
                          'WHERE address_id=1; SELECT ROW_COUNT(); ROLLBACK;')
        self.assertEqual(result, '0')

    def test_address_string_changes_cannot_use_collation_equivalence(self):
        for column, value in [('recipient', 'ALEX DEMO'), ('recipient', 'Álex Demo'),
                              ('recipient', 'Alex Demo '), ('phone', '13800000002 '),
                              ('region', 'shenzhen, guangdong'), ('street', '1 EXAMPLE ROAD'),
                              ('postal_code', '518000 ')]:
            with self.subTest(column=column, value=value):
                _, error = query(f"START TRANSACTION; UPDATE address SET {column}='{value}' "
                                 "WHERE address_id=1; ROLLBACK;", success=False)
                self.assertIn('Address rows are immutable', error)

    def test_replacement_address_retains_buyer_and_old_history(self):
        result, _ = query("START TRANSACTION; INSERT INTO address(user_id,recipient,phone,region,street,postal_code) "
                          "SELECT user_id,recipient,phone,region,'Replacement street',postal_code FROM address WHERE address_id=1; "
                          "INSERT INTO `order`(address_id) VALUES(LAST_INSERT_ID()); "
                          "SELECT v.buyer_id,v.line_count,v.amount,a.street FROM v_order_summary v "
                          "JOIN address a USING(address_id) WHERE order_id=LAST_INSERT_ID(); "
                          "SELECT street FROM address WHERE address_id=1; ROLLBACK;")
        self.assertEqual(result, '2\t0\t0.00\tReplacement street\n1 Example Road')
        deleted, _ = query('START TRANSACTION; DELETE FROM address WHERE address_id=11; SELECT ROW_COUNT(); ROLLBACK;')
        self.assertEqual(deleted, '1')

    def test_selected_foreign_keys_and_required_payment_values(self):
        for sql in ["INSERT INTO `order`(address_id) VALUES(99999)",
                    "INSERT INTO complaint(order_item_id,category,reason) VALUES(99999,'other','Probe')",
                    'DELETE FROM address WHERE address_id=1']:
            with self.subTest(sql=sql):
                _, error = query('START TRANSACTION; '+sql+'; ROLLBACK;', success=False)
                self.assertIn('foreign key constraint fails', error)
        for sql in ["UPDATE payment SET transaction_ref=NULL WHERE order_id=1",
                    "UPDATE payment SET paid_time=NULL WHERE order_id=1",
                    "UPDATE payment SET paid_time=NOW() WHERE order_id=5"]:
            with self.subTest(sql=sql):
                _, error = query('START TRANSACTION; '+sql+'; ROLLBACK;', success=False)
                self.assertIn('Check constraint', error)
        for sql in ['UPDATE `order` SET address_id=NULL WHERE order_id=1',
                    'UPDATE complaint SET order_item_id=NULL WHERE complaint_id=1']:
            with self.subTest(sql=sql):
                _, error = query('START TRANSACTION; '+sql+'; ROLLBACK;', success=False)
                self.assertIn('cannot be null', error)

    def test_member_e_unchanged_nine_reports_match_published_results(self):
        config = assert_isolated()
        command = [part for part in mysql_command(config['database']) if part != '--skip-column-names']
        result = subprocess.run(command, input='source sql/member_e/demo.sql\n', cwd=ROOT,
                                text=True, capture_output=True, encoding='utf-8', timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        expected = (ROOT/'docs/member-e/seed-results.tsv').read_text(encoding='utf-8')
        self.assertEqual(result.stdout.strip(), expected.strip())


if __name__ == '__main__':
    unittest.main(verbosity=2)
