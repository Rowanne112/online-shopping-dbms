"""HTTP tests for Member D Product CRUD against the selected product table.

These tests reuse Member C's isolated MySQL/PHP harness. They create only
rows whose SKU starts with DTEST- and remove them in tearDown.
"""
import os
import uuid
import unittest
import urllib.parse

from auth_http_test import Browser
from database_test import query
from test_environment import assert_http_target, reset_rate_limits

BASE = os.getenv('APP_URL', 'http://127.0.0.1:8088').rstrip('/')


class ProductHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert_http_target(BASE)

    def setUp(self):
        reset_rate_limits()
        self.browser = Browser()
        self.sku = 'DTEST-' + uuid.uuid4().hex[:12].upper()
        self.title = 'D-Test Widget ' + self.sku[-6:]

    def tearDown(self):
        query("DELETE FROM product WHERE sku LIKE 'DTEST-%'")

    def login(self, username='admin', password='admin123'):
        status, url, html, _ = self.browser.login(username, password)
        self.assertEqual(status, 200)
        self.assertTrue(url.endswith('/account.php'), (url, html[:200]))
        return html

    def fields(self, path, extra):
        data = {
            'csrf_token': self.browser.csrf(path),
            'sku': self.sku,
            'title': self.title,
            'description': 'A disposable test product.',
            'specification': 'Unit test pack',
            'category_id': '10',
            'price': '12.50',
            'stock': '3',
            'status': '1',
        }
        data.update(extra)
        return data

    def create_product(self, extra=None):
        payload = self.fields('product.php?action=add', extra or {})
        return self.browser.request('product.php?action=add', data=payload)

    def product_id(self):
        row, _ = query("SELECT product_id FROM product WHERE sku='" + self.sku + "'")
        self.assertTrue(row, 'expected the test product to exist')
        return int(row.split('\t')[0] if '\t' in row else row)

    def test_anonymous_visitors_are_sent_to_sign_in(self):
        _, url, html, _ = self.browser.request('product.php')
        self.assertTrue(url.endswith('/index.php'))
        self.assertNotIn('Product management', html)

    def test_list_shows_listed_english_catalog_and_hides_unlisted(self):
        self.login()
        status, url, html, _ = self.browser.request('product.php?action=list')
        self.assertEqual(status, 200)
        self.assertTrue('product.php' in url)
        self.assertIn('Product management', html)
        self.assertIn('Wireless Mouse', html)
        self.assertIn('Apply filters', html)
        self.assertIn('Add product', html)
        self.assertNotIn('Skipping Rope', html)
        self.assertNotIn('全新', html)
        self.assertNotIn('商品管理', html)
        self.assertNotIn('数码电子', html)

    def test_admin_all_statuses_includes_unlisted_products(self):
        self.login('admin', 'admin123')
        _, _, html, _ = self.browser.request('product.php?action=list&scope=all')
        self.assertIn('Skipping Rope', html)
        self.assertIn('Unlisted', html)

    def test_keyword_and_category_filters(self):
        self.login()
        _, _, html, _ = self.browser.request('product.php?action=list&q=Wireless')
        self.assertIn('Wireless Mouse', html)
        self.assertNotIn('USB-C Cable', html)
        _, _, html, _ = self.browser.request('product.php?action=list&category_id=6')
        self.assertIn('Database Workbook', html)
        self.assertNotIn('Wireless Mouse', html)

    def test_create_edit_delete_success_messages_are_english(self):
        self.login()
        status, url, html, _ = self.create_product()
        self.assertEqual(status, 200)
        self.assertIn('Product created successfully.', html)
        self.assertIn(self.title, html)
        product_id = self.product_id()

        payload = self.fields('product.php?action=edit&id=' + str(product_id), {
            'product_id': str(product_id),
            'price': '15.00',
            'title': self.title + ' Edited',
        })
        status, _, html, _ = self.browser.request(
            'product.php?action=edit&id=' + str(product_id), data=payload)
        self.assertEqual(status, 200)
        self.assertIn('Product updated successfully.', html)
        self.assertIn(self.title + ' Edited', html)
        self.assertIn('15.00', html)

        token = self.browser.csrf('product.php?action=list')
        status, _, html, _ = self.browser.request('product.php?action=delete', data={
            'csrf_token': token,
            'product_id': str(product_id),
        })
        self.assertEqual(status, 200)
        self.assertIn('Product deleted successfully.', html)
        count, _ = query("SELECT COUNT(*) FROM product WHERE sku='" + self.sku + "'")
        self.assertEqual(count, '0')

    def test_delete_of_order_referenced_product_is_blocked_without_sql_errors(self):
        self.login()
        token = self.browser.csrf('product.php?action=list')
        status, _, html, _ = self.browser.request('product.php?action=delete', data={
            'csrf_token': token,
            'product_id': '1',
        })
        self.assertEqual(status, 200)
        self.assertIn('Cannot delete this product', html)
        self.assertRegex(html, r'order|favorite|cart', html)
        self.assertNotIn('SQLSTATE', html)
        self.assertNotIn('Cannot delete or update a parent row', html)
        self.assertNotIn('Fatal error', html)
        count, _ = query('SELECT COUNT(*) FROM product WHERE product_id=1')
        self.assertEqual(count, '1')

    def test_seller_can_only_change_own_products(self):
        self.login('user1', 'u1pass123')
        _, _, html, _ = self.browser.request('product.php?action=list')
        self.assertIn('Read only', html)
        _, _, html, _ = self.browser.request('product.php?action=edit&id=1')
        self.assertIn('only the seller or an administrator', html)
        self.assertNotIn('Save changes', html)

        status, _, html, _ = self.create_product()
        self.assertEqual(status, 200)
        self.assertIn('Product created successfully.', html)
        product_id = self.product_id()
        owner, _ = query("SELECT seller_id FROM product WHERE product_id=" + str(product_id))
        self.assertEqual(owner, '2')

        payload = self.fields('product.php?action=edit&id=' + str(product_id), {
            'product_id': str(product_id),
            'title': self.title + ' Mine',
        })
        _, _, html, _ = self.browser.request(
            'product.php?action=edit&id=' + str(product_id), data=payload)
        self.assertIn('Product updated successfully.', html)
        self.assertIn(self.title + ' Mine', html)

        other = Browser()
        other.login('user2', 'u1pass123')
        token = other.csrf('product.php?action=list')
        _, _, html, _ = other.request('product.php?action=edit&id=' + str(product_id), data={
            'csrf_token': token,
            'sku': self.sku,
            'title': 'Hijacked',
            'description': 'A disposable test product.',
            'specification': 'Unit test pack',
            'category_id': '10',
            'price': '12.50',
            'stock': '3',
            'status': '1',
            'product_id': str(product_id),
        })
        self.assertIn('only the seller or an administrator', html)
        title, _ = query("SELECT title FROM product WHERE product_id=" + str(product_id))
        self.assertNotEqual(title, 'Hijacked')

    def test_validation_and_duplicate_sku_stay_in_english(self):
        self.login()
        _, _, html, _ = self.create_product({'price': '0'})
        self.assertIn('Price must be greater than zero.', html)
        count, _ = query("SELECT COUNT(*) FROM product WHERE sku='" + self.sku + "'")
        self.assertEqual(count, '0')

        _, _, html, _ = self.create_product({'stock': '-1'})
        self.assertIn('Stock cannot be negative.', html)

        _, _, html, _ = self.create_product({'sku': 'ACC-001', 'title': self.title})
        self.assertIn('SKU already exists', html)
        self.assertNotIn('SQLSTATE', html)
        self.assertNotIn('Duplicate entry', html)

    def test_csrf_is_required_for_mutations(self):
        self.login()
        status, _, html, _ = self.browser.request('product.php?action=add', data={
            'csrf_token': 'wrong',
            'sku': self.sku,
            'title': self.title,
            'description': 'A disposable test product.',
            'specification': 'Unit test pack',
            'category_id': '10',
            'price': '12.50',
            'stock': '3',
            'status': '1',
        })
        self.assertEqual(status, 403)
        self.assertIn('form has expired', html)
        count, _ = query("SELECT COUNT(*) FROM product WHERE sku='" + self.sku + "'")
        self.assertEqual(count, '0')

    def test_keyword_injection_does_not_surface_sql(self):
        self.login()
        payload = urllib.parse.quote("' OR 1=1 --")
        status, _, html, _ = self.browser.request('product.php?action=list&q=' + payload)
        self.assertEqual(status, 200)
        self.assertNotIn('SQLSTATE', html)
        self.assertNotIn('Fatal error', html)
        self.assertNotIn('sqlstate', html.lower())
        self.assertIn('Product management', html)

    def test_seller_list_includes_own_unlisted_but_not_others(self):
        self.login('user1', 'u1pass123')
        self.create_product()
        product_id = self.product_id()
        payload = self.fields('product.php?action=edit&id=' + str(product_id), {
            'product_id': str(product_id),
            'status': '0',
        })
        _, _, html, _ = self.browser.request(
            'product.php?action=edit&id=' + str(product_id), data=payload)
        self.assertIn('Product updated successfully.', html)

        _, _, html, _ = self.browser.request('product.php?action=list')
        self.assertIn(self.title, html)
        self.assertIn('Unlisted', html)
        self.assertNotIn('Skipping Rope', html)

        other = Browser()
        other.login('user2', 'u1pass123')
        _, _, html, _ = other.request('product.php?action=list')
        self.assertNotIn(self.title, html)

    def test_edit_of_missing_product_is_not_reported_as_updated(self):
        self.login()
        payload = self.fields('product.php?action=list', {
            'product_id': '99999',
            'title': self.title,
        })
        _, _, html, _ = self.browser.request('product.php?action=edit&id=99999', data=payload)
        self.assertNotIn('Product updated successfully.', html)
        self.assertIn('Product not found.', html)

    def test_notice_query_string_does_not_fake_success(self):
        self.login()
        _, _, html, _ = self.browser.request('product.php?action=list&notice=created')
        self.assertNotIn('Product created successfully.', html)

    def test_percent_in_search_is_literal_not_a_wildcard(self):
        self.login()
        _, _, html, _ = self.browser.request(
            'product.php?action=list&q=' + urllib.parse.quote('%'))
        self.assertEqual(html.count('Wireless Mouse'), 0)
        self.assertIn('Product management', html)

    def test_delete_blocked_when_only_cart_references_the_product(self):
        self.login('user1', 'u1pass123')
        self.create_product()
        product_id = self.product_id()
        query('INSERT INTO cart(user_id,product_id,quantity) VALUES(3,' + str(product_id) + ',1)')
        token = self.browser.csrf('product.php?action=list')
        _, _, html, _ = self.browser.request('product.php?action=delete', data={
            'csrf_token': token,
            'product_id': str(product_id),
        })
        self.assertIn('Cannot delete this product', html)
        self.assertIn('cart', html)
        self.assertNotIn('SQLSTATE', html)
        count, _ = query("SELECT COUNT(*) FROM product WHERE product_id=" + str(product_id))
        self.assertEqual(count, '1')
