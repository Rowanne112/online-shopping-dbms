"""Real HTTP authentication tests; use a disposable seeded database.

Start PHP first. APP_URL defaults to http://127.0.0.1:8088.
PHP_SESSION_DIR optionally enables the idle-timeout file fixture.
Tests create and delete only their unique auth_test_* accounts.
"""
import http.cookiejar
import os
from pathlib import Path
import re
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid
import subprocess

from database_test import query

BASE = os.getenv('APP_URL', 'http://127.0.0.1:8088').rstrip('/')


class Browser:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def request(self, path='index.php', data=None):
        if data is not None:
            data = urllib.parse.urlencode(data).encode()
        try:
            response = self.opener.open(BASE + '/' + path, data=data)
        except urllib.error.HTTPError as error:
            response = error
        try:
            return response.status, response.geturl(), response.read().decode(), response.headers
        finally:
            response.close()

    def csrf(self, path='index.php'):
        status, _, html, _ = self.request(path)
        assert status == 200, (status, html)
        match = re.search(r'name="csrf_token" value="([a-f0-9]+)"', html)
        assert match, 'Expected a CSRF token in the rendered form'
        return match.group(1)

    def login(self, username='user1', password='u1pass123'):
        return self.request(data={'login': '1', 'username': username, 'password': password,
                                  'csrf_token': self.csrf()})

    def session_id(self):
        return next((c.value for c in self.jar if c.name == 'SHOPSESSID'), '')


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.browser = Browser()
        self.username = 'auth_test_' + uuid.uuid4().hex[:12]

    def tearDown(self):
        query("DELETE FROM user WHERE username='" + self.username + "'")

    def register(self, **overrides):
        fields = {'register': '1', 'r_username': self.username, 'r_password': 'StrongPass123!',
                  'r_confirm': 'StrongPass123!', 'r_phone': '13800009999',
                  'r_email': '', 'csrf_token': self.browser.csrf()}
        fields.update(overrides)
        return self.browser.request(data=fields)

    def test_registration_stores_hash_and_cannot_choose_admin(self):
        status, _, html, _ = self.register(role='admin', status='0')
        self.assertEqual(status, 200)
        self.assertIn('Registration successful', html)
        row, _ = query("SELECT role,status,password FROM user WHERE username='" + self.username + "'")
        role, state, hashed = row.split('\t')
        self.assertEqual((role, state), ('user', '1'))
        self.assertTrue(hashed.startswith('$2y$') or hashed.startswith('$argon2'))
        self.assertNotIn('StrongPass123!', hashed)
        status, url, html, _ = self.browser.login(self.username, 'StrongPass123!')
        self.assertEqual(status, 200)
        self.assertTrue(url.endswith('/account.php'))
        self.assertIn(self.username, html)

    def test_duplicate_username_and_email(self):
        self.register()
        _, _, html, _ = self.register()
        self.assertIn('already in use', html)
        row, _ = query("SELECT COUNT(*) FROM user WHERE username='" + self.username + "'")
        self.assertEqual(row, '1')
        _, _, html, _ = self.register(r_username=self.username + 'x', r_email='user1@example.com')
        self.assertIn('already in use', html)

    def test_invalid_registration_does_not_create_user(self):
        cases = [{'r_password': 'short', 'r_confirm': 'short'}, {'r_confirm': 'different'},
                 {'r_password': 'a'*73, 'r_confirm': 'a'*73}, {'r_phone': 'bad'},
                 {'r_email': 'bad'}, {'r_username': 'a<script>'}, {'r_username[]': 'array', 'r_username': ''},
                 {'r_email[]': 'malformed'}]
        for fields in cases:
            with self.subTest(fields=fields):
                status, _, html, _ = self.register(**fields)
                self.assertEqual(status, 200)
                self.assertNotIn('Registration successful', html)
                row, _ = query("SELECT COUNT(*) FROM user WHERE username='" + self.username + "'")
                self.assertEqual(row, '0')

    def test_csrf_missing_wrong_and_array_are_rejected(self):
        for csrf in ['', 'wrong', ['array']]:
            fields = {'login':'1', 'username':'user1', 'password':'u1pass123'}
            fields['csrf_token[]' if isinstance(csrf,list) else 'csrf_token'] = csrf
            status, _, html, _ = self.browser.request(data=fields)
            self.assertEqual(status, 403)
            self.assertIn('form has expired', html)
        status, _, _, _ = self.register(csrf_token='wrong')
        self.assertEqual(status, 403)

    def test_wrong_password_frozen_account_and_sql_injection(self):
        for name, password in [('user1','incorrect'), ('frozen','Frozen123!'),
                               ("' OR 1=1 --",'u1pass123'), ('missing','u1pass123')]:
            status, url, html, _ = self.browser.login(name,password)
            self.assertEqual(status,200)
            self.assertTrue(url.endswith('/index.php'))
            self.assertIn('Invalid username or password',html)
        self.assertNotIn('SQL',html)

    def test_array_shaped_login_is_validation_error(self):
        status, _, html, _ = self.browser.request(data={
            'login':'1', 'username[]':'user1', 'password[]':'u1pass123',
            'csrf_token':self.browser.csrf()})
        self.assertEqual(status,200)
        self.assertIn('Enter your username and password',html)

    def test_database_query_failure_has_generic_english_response(self):
        self.browser.login()
        query('RENAME TABLE user TO user_auth_probe')
        try:
            status, _, html, _ = self.browser.request('account.php')
            self.assertEqual(status,503)
            self.assertIn('temporarily unavailable',html)
            self.assertNotIn('SELECT',html)
            self.assertNotIn('Fatal error',html)
        finally:
            query('RENAME TABLE user_auth_probe TO user')

    def test_protected_routes_require_login(self):
        for path in ['account.php','home.php','admin.php']:
            _, url, html, _ = self.browser.request(path)
            self.assertTrue(url.endswith('/index.php'))
            self.assertNotIn('Your account',html)

    def test_session_rotation_roles_and_legacy_routes(self):
        self.browser.csrf()
        before = self.browser.session_id()
        self.assertTrue(before)
        status, _, html, headers = self.browser.login()
        self.assertEqual(status,200)
        self.assertNotEqual(before,self.browser.session_id())
        self.assertIn('Customer',html)
        self.assertEqual(headers['Cache-Control'],'no-store')
        for path in ['home.php','admin.php']:
            _, url, _, _ = self.browser.request(path)
            self.assertTrue(url.endswith('/account.php'))
        admin = Browser()
        _, _, html, _ = admin.login('admin','admin123')
        self.assertIn('Administrator',html)

    @unittest.skipUnless(os.name == 'nt','Case-insensitive legacy filenames are a Windows behavior')
    def test_mixed_case_legacy_routes_do_not_execute_old_queries(self):
        self.browser.login('admin','admin123')
        for path in ['HoMe.php','AdMiN.php']:
            with self.subTest(path=path):
                status,url,html,_=self.browser.request(path)
                self.assertEqual(status,200)
                self.assertTrue(url.endswith('/account.php'))
                self.assertIn('Your account',html)
                self.assertNotIn('Fatal error',html)

    def test_logout_does_not_depend_on_database_availability(self):
        self.browser.login()
        old_session=self.browser.session_id()
        token=self.browser.csrf('account.php')
        query('RENAME TABLE user TO user_auth_probe')
        try:
            status,url,_,_=self.browser.request('logout.php',{'csrf_token':token})
        finally:
            query('RENAME TABLE user_auth_probe TO user')
        self.assertEqual(status,200)
        self.assertTrue(url.endswith('/index.php'))
        request=urllib.request.Request(BASE+'/account.php',headers={'Cookie':'SHOPSESSID='+old_session})
        with Browser().opener.open(request) as response:
            self.assertTrue(response.geturl().endswith('/index.php'))

    def test_frozen_user_and_role_changes_are_rechecked(self):
        self.register()
        self.browser.login(self.username,'StrongPass123!')
        query("UPDATE user SET role='admin' WHERE username='" + self.username + "'")
        _, _, html, _ = self.browser.request('account.php')
        self.assertIn('Administrator',html)
        query("UPDATE user SET role='user' WHERE username='" + self.username + "'")
        _, _, html, _ = self.browser.request('account.php')
        self.assertIn('Customer',html)
        query("UPDATE user SET status=0 WHERE username='" + self.username + "'")
        _, url, _, _ = self.browser.request('account.php')
        self.assertTrue(url.endswith('/index.php'))

    def test_logout_requires_csrf_and_invalidates_old_cookie(self):
        self.browser.login()
        old_session = self.browser.session_id()
        status, _, html, _ = self.browser.request('logout.php')
        self.assertEqual(status,200)
        self.assertIn('Sign out',html)
        _, url, _, _ = self.browser.request('account.php')
        self.assertTrue(url.endswith('/account.php'))
        status, _, _, _ = self.browser.request('logout.php', {'csrf_token':'wrong'})
        self.assertEqual(status,403)
        _, url, _, _ = self.browser.request('account.php')
        self.assertTrue(url.endswith('/account.php'))
        token=self.browser.csrf('account.php')
        _, url, _, _ = self.browser.request('logout.php', {'csrf_token':token})
        self.assertTrue(url.endswith('/index.php'))
        replay=Browser()
        request=urllib.request.Request(BASE+'/account.php', headers={'Cookie':'SHOPSESSID='+old_session})
        with replay.opener.open(request) as response:
            self.assertTrue(response.geturl().endswith('/index.php'))

    @unittest.skipUnless(os.getenv('PHP_SESSION_DIR'),'Set PHP_SESSION_DIR to test idle expiration')
    def test_idle_expiration_revokes_session(self):
        self.browser.login()
        path=Path(os.environ['PHP_SESSION_DIR'])/('sess_'+self.browser.session_id())
        session=path.read_text()
        self.assertIn('last_activity|i:',session)
        session=re.sub(r'last_activity\|i:\d+;', f'last_activity|i:{int(time.time())-1900};',session)
        path.write_text(session)
        _,url,_,_=self.browser.request('account.php')
        self.assertTrue(url.endswith('/index.php'))

    @unittest.skipUnless(os.getenv('PHP_SESSION_DIR') and os.getenv('PHP_BIN'),
                         'Set PHP_SESSION_DIR and PHP_BIN to test session storage retention')
    def test_session_storage_retains_full_idle_window(self):
        self.browser.login()
        path=Path(os.environ['PHP_SESSION_DIR'])/('sess_'+self.browser.session_id())
        # File age and application idle age differ under PHP lazy-write behavior.
        age=time.time()-1500
        os.utime(path,(age,age))
        subprocess.run([os.environ['PHP_BIN'],'-d','session.save_path='+os.environ['PHP_SESSION_DIR'],
                        '-d','session.gc_probability=0','-r',
                        "require 'web/includes/session.php'; session_gc(); session_destroy();"],
                       cwd=Path(__file__).resolve().parents[1],check=True,capture_output=True)
        _,url,_,_=self.browser.request('account.php')
        self.assertTrue(url.endswith('/account.php'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
