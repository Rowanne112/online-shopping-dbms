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
from unittest.mock import patch
import hashlib
import json

from database_test import query
from test_environment import assert_http_target, reset_rate_limits, unavailable_user_table,session_file,owned_directory,mysql_command,assert_isolated

BASE = os.getenv('APP_URL', 'http://127.0.0.1:8088').rstrip('/')


class Browser:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        class OwnedRequests(urllib.request.BaseHandler):
            def http_request(self,request):
                origin=urllib.parse.urlsplit(request.full_url)
                assert_http_target(origin.scheme+'://'+origin.netloc)
                return request
            https_request=http_request
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),OwnedRequests(),urllib.request.HTTPCookieProcessor(self.jar))

    def request(self, path='index.php', data=None, method=None):
        if data is not None:
            data = urllib.parse.urlencode(data).encode()
        try:
            request=urllib.request.Request(BASE + '/' + path,data=data,method=method)
            response = self.opener.open(request,timeout=15)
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
    @classmethod
    def setUpClass(cls):
        assert_http_target(BASE)

    def setUp(self):
        reset_rate_limits()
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

    def test_malformed_action_values_are_rejected(self):
        for action in [{'login[]':'1'},{'login':'unexpected'},{'register[]':'1'},
                       {'login':'1','register':'1'}]:
            with self.subTest(action=action):
                fields={'username':'user1','password':'u1pass123','csrf_token':self.browser.csrf()}
                status,_,_,_=self.browser.request(data=fields|action)
                self.assertEqual(status,400)
                _,url,_,_=self.browser.request('account.php')
                self.assertTrue(url.endswith('/index.php'))

    def test_logout_rejects_unexpected_methods_without_ending_session(self):
        self.browser.login()
        for method in ['PUT','DELETE','OPTIONS']:
            with self.subTest(method=method):
                status,_,html,headers=self.browser.request('logout.php',method=method)
                self.assertEqual(status,405)
                self.assertIn('POST',headers['Allow'])
                self.assertNotIn('Fatal error',html)
        _,url,_,_=self.browser.request('account.php')
        self.assertTrue(url.endswith('/account.php'))

    def test_anonymous_bad_logout_does_not_claim_signed_in(self):
        status,_,html,_=self.browser.request('logout.php',{'csrf_token':'wrong'})
        self.assertEqual(status,403)
        self.assertNotIn('You are signed in as',html)

    def test_login_limit_survives_new_cookie_jar_and_username_case(self):
        for _ in range(5):
            status,_,_,_=self.browser.login('user1','incorrect')
            self.assertEqual(status,200)
        other=Browser()
        status,_,html,headers=other.login('USER1','u1pass123')
        self.assertEqual(status,429)
        self.assertGreater(int(headers['Retry-After']),0)
        self.assertIn('Too many sign-in attempts',html)
        self.assertNotIn('incorrect',html)

    def test_success_clears_user_failure_counter(self):
        for _ in range(4):
            self.browser.login('user1','incorrect')
        _,url,_,_=self.browser.login()
        self.assertTrue(url.endswith('/account.php'))
        token=self.browser.csrf('account.php')
        self.browser.request('logout.php',{'csrf_token':token})
        for _ in range(5):
            status,_,_,_=self.browser.login('user1','incorrect')
            self.assertEqual(status,200)
        self.assertEqual(self.browser.login()[0],429)

    def test_ip_limit_covers_attempts_against_different_users(self):
        for index in range(20):
            status,_,_,_=self.browser.login('missing_'+str(index),'incorrect')
            self.assertEqual(status,200)
        self.assertEqual(Browser().login('user2','u1pass123')[0],429)

    def test_login_limit_expires_without_sleeping(self):
        for _ in range(5):
            self.browser.login('user1','incorrect')
        config=assert_http_target(BASE)
        path=Path(config['rate_dir'])/(hashlib.sha256(b'127.0.0.1').hexdigest()+'.json')
        state=json.loads(path.read_text())
        state['start']=int(time.time())-901
        path.write_text(json.dumps(state))
        _,url,_,_=self.browser.login()
        self.assertTrue(url.endswith('/account.php'))

    def test_corrupt_rate_storage_fails_closed_without_leaking_paths(self):
        config=assert_http_target(BASE)
        path=Path(config['rate_dir'])/(hashlib.sha256(b'127.0.0.1').hexdigest()+'.json')
        path.write_text('not-json')
        status,_,html,_=self.browser.login()
        self.assertEqual(status,503)
        self.assertIn('temporarily unavailable',html)
        self.assertNotIn(config['rate_dir'],html)
        self.assertNotIn('JsonException',html)

    def test_utf8_password_roundtrip_and_strict_phone_http(self):
        _,_,html,_=self.register(r_password='好'*24,r_confirm='好'*24,r_phone='+8613800009999')
        self.assertIn('Registration successful',html)
        _,url,_,_=self.browser.login(self.username,'好'*24)
        self.assertTrue(url.endswith('/account.php'))

    def test_database_query_failure_has_generic_english_response(self):
        self.browser.login()
        with unavailable_user_table():
            status, _, html, _ = self.browser.request('account.php')
            self.assertEqual(status,503)
            self.assertIn('temporarily unavailable',html)
            self.assertNotIn('SELECT',html)
            self.assertNotIn('Fatal error',html)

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
        with unavailable_user_table():
            status,url,_,_=self.browser.request('logout.php',{'csrf_token':token})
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
        path=session_file(self.browser.session_id())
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
        path=session_file(self.browser.session_id())
        # File age and application idle age differ under PHP lazy-write behavior.
        age=time.time()-1500
        os.utime(path,(age,age))
        subprocess.run([os.environ['PHP_BIN'],'-d','session.save_path='+str(owned_directory('session_dir')),
                        '-d','session.gc_probability=0','-r',
                        "require 'web/includes/session.php'; session_gc(); session_destroy();"],
                       cwd=Path(__file__).resolve().parents[1],check=True,capture_output=True)
        _,url,_,_=self.browser.request('account.php')
        self.assertTrue(url.endswith('/account.php'))

    def test_rehash_cannot_overwrite_concurrent_password_rotation(self):
        config=assert_isolated()
        hashes=subprocess.check_output([os.environ['PHP_BIN'],'-r',
            "echo password_hash('StrongPass123!',PASSWORD_BCRYPT,['cost'=>4]),PHP_EOL,password_hash('RotatedPass123!',PASSWORD_DEFAULT);"],text=True).splitlines()
        old,new=hashes
        query("INSERT INTO user(username,password,phone) VALUES('"+self.username+"','"+old+"','13800009999')")
        command=mysql_command(os.environ['DB_NAME'])+['--unbuffered']
        rotator=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
        actor=None
        try:
            rotator.stdin.write("START TRANSACTION; UPDATE user SET password='"+new+"' WHERE username='"+self.username+"'; SELECT 'LOCK_HELD';\n")
            rotator.stdin.flush()
            self.assertEqual(rotator.stdout.readline().strip(),'LOCK_HELD')
            script=("require 'web/includes/db_config.php'; require 'web/includes/auth_functions.php'; "
                    "echo $conn->thread_id,PHP_EOL; flush(); "
                    "$u=authenticate_user($conn,$argv[1],$argv[2]); echo $u===null?'rejected':'accepted';")
            environment=os.environ.copy(); environment.update(APP_ENV='demo',DB_PASSWORD='')
            actor=subprocess.Popen([os.environ['PHP_BIN'],*config['php_options'],'-r',script,'--',self.username,'StrongPass123!'],
                                   cwd=Path(__file__).resolve().parents[1],env=environment,
                                   stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
            connection=int(actor.stdout.readline().strip())
            deadline=time.monotonic()+10
            while True:
                waiting,_=query('SELECT COUNT(*) FROM performance_schema.data_lock_waits w '
                    'JOIN performance_schema.threads t ON w.REQUESTING_THREAD_ID=t.THREAD_ID '
                    f'WHERE t.PROCESSLIST_ID={connection}')
                if int(waiting)>0: break
                self.assertLess(time.monotonic(),deadline,'Authentication never reached the locked update')
                time.sleep(.02)
            rotator.stdin.write('COMMIT;\nquit\n'); rotator.stdin.flush(); rotator.wait(timeout=10)
            output,error=actor.communicate(timeout=10)
            self.assertEqual(error,''); self.assertEqual(output,'rejected')
            actual,_=query("SELECT password FROM user WHERE username='"+self.username+"'")
            self.assertEqual(actual,new)
        finally:
            if rotator.poll() is None: rotator.kill()
            rotator.communicate(timeout=10)
            if actor is not None:
                if actor.poll() is None: actor.kill()
                actor.communicate(timeout=10)


class ProductionConfigTests(unittest.TestCase):
    def setUp(self):
        assert_http_target(os.environ['PRODUCTION_APP_URL'])
        reset_rate_limits()

    def test_public_demo_hashes_are_disabled_in_production(self):
        url=os.environ['PRODUCTION_APP_URL']
        assert_http_target(url)
        browser=Browser()
        # Separate cookie jars and explicit targets; never use an arbitrary URL.
        with patch(__name__+'.BASE',url):
            status,where,html,_=browser.login('admin','admin123')
        self.assertEqual(status,200)
        self.assertTrue(where.endswith('/index.php'))
        self.assertIn('Invalid username or password',html)

    def test_missing_database_credentials_fail_safely(self):
        url=os.environ['UNCONFIGURED_APP_URL']
        assert_http_target(url)
        request=urllib.request.Request(url+'/index.php')
        try:
            response=urllib.request.urlopen(request,timeout=10)
        except urllib.error.HTTPError as error:
            response=error
        with response:
            html=response.read().decode()
            self.assertEqual(response.status,503)
            self.assertIn('temporarily unavailable',html)
            self.assertNotIn('root',html)

    def test_demo_credentials_stay_disabled_after_rehash(self):
        old,_=query("SELECT password FROM user WHERE username='admin'")
        new=subprocess.check_output([os.environ['PHP_BIN'],'-r',
            "echo password_hash('admin123',PASSWORD_DEFAULT);"],text=True).strip()
        query("UPDATE user SET password='"+new+"' WHERE username='admin'")
        try:
            with patch(__name__+'.BASE',os.environ['PRODUCTION_APP_URL']):
                status,url,html,_=Browser().login('admin','admin123')
            self.assertEqual(status,200)
            self.assertTrue(url.endswith('/index.php'))
            self.assertIn('Invalid username or password',html)
        finally:
            query("UPDATE user SET password='"+old+"' WHERE username='admin'")

    def test_real_registered_account_works_in_production_mode(self):
        name='prod_test_'+uuid.uuid4().hex[:12]
        try:
            with patch(__name__+'.BASE',os.environ['PRODUCTION_APP_URL']):
                browser=Browser()
                fields=dict(register='1',r_username=name,r_password='StrongPass123!',
                            r_confirm='StrongPass123!',r_phone='13800009999',
                            r_email='',csrf_token=browser.csrf())
                _,_,html,_=browser.request(data=fields)
                self.assertIn('Registration successful',html)
                _,url,html,_=browser.login(name,'StrongPass123!')
                self.assertTrue(url.endswith('/account.php'))
                self.assertIn(name,html)
        finally:
            query("DELETE FROM user WHERE username='"+name+"'")

    def test_demo_and_unmarked_sessions_cannot_enter_production_after_rotation(self):
        old,_=query("SELECT password FROM user WHERE username='admin'")
        strong=subprocess.check_output([os.environ['PHP_BIN'],'-r',
            "echo password_hash('RotatedAdmin123!',PASSWORD_DEFAULT);"],text=True).strip()
        try:
            for rotate,unmark in [(False,False),(True,False),(True,True)]:
                query("UPDATE user SET password='"+old+"' WHERE username='admin'")
                browser=Browser(); browser.login('admin','admin123')
                cookie=browser.session_id()
                if unmark:
                    path=session_file(cookie)
                    state=path.read_text()
                    state=re.sub(r'auth_environment\|s:\d+:"[^"]*";','',state)
                    state=re.sub(r'used_demo_password\|b:[01];','',state)
                    path.write_text(state)
                if rotate: query("UPDATE user SET password='"+strong+"' WHERE username='admin'")
                request=urllib.request.Request(os.environ['PRODUCTION_APP_URL']+'/account.php',headers={'Cookie':'SHOPSESSID='+cookie})
                with Browser().opener.open(request) as response:
                    self.assertTrue(response.geturl().endswith('/index.php'))
        finally:
            query("UPDATE user SET password='"+old+"' WHERE username='admin'")


if __name__ == '__main__':
    unittest.main(verbosity=2)
