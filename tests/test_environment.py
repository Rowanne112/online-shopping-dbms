"""Safety boundary shared by tests that can change MySQL or HTTP state.

Only tools/verify_member_c.py creates accepted manifests. A database name or
an opt-in variable alone never authorizes mutations against an arbitrary server.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import subprocess
import uuid
import hashlib
import hmac
import secrets
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def refuse(reason):
    raise RuntimeError('Refusing test mutations: ' + reason)


def load_environment():
    if os.getenv('MEMBER_C_TEST_ALLOW_MUTATION') != '1':
        refuse('use tools/verify_member_c.py to explicitly opt into an isolated run')
    path = Path(os.getenv('MEMBER_C_TEST_CONFIG', '')).resolve()
    if not path.is_relative_to((ROOT / '.local' / 'audit').resolve()) or not path.is_file():
        refuse('the generated local test manifest is missing')
    config = json.loads(path.read_text(encoding='utf-8'))
    token = os.getenv('MEMBER_C_TEST_TOKEN', '')
    if len(token) < 32 or token != config.get('token'):
        refuse('the run token does not match the manifest')
    run_id = config.get('run_id', '')
    if not re.fullmatch(r'[a-f0-9]{12}', run_id):
        refuse('invalid run identifier')
    if config.get('database') != 'member_c_test_' + run_id:
        refuse('the database is outside the disposable namespace')
    if os.getenv('DB_HOST', '127.0.0.1') != '127.0.0.1' or config.get('host') != '127.0.0.1':
        refuse('only loopback is allowed')
    if config.get('port') == 3306 or not 1024 < int(config.get('port', 0)) < 65536:
        refuse('the default/shared MySQL port is forbidden')
    if int(os.getenv('DB_PORT', '0')) != config['port']:
        refuse('DB_PORT differs from the owned instance')
    database = os.getenv('DB_NAME', '')
    probe_pattern = r'member_c_probe_' + run_id + r'_[a-f0-9]{12}'
    if database != config['database'] and not re.fullmatch(probe_pattern, database):
        refuse('DB_NAME is not owned by this run')
    data_dir = Path(config['data_dir']).resolve()
    marker = data_dir.parent / 'member-c-test-owner.json'
    if not marker.is_file():
        refuse('the instance owner marker is missing')
    owner = json.loads(marker.read_text(encoding='utf-8'))
    if owner.get('token') != token or owner.get('run_id') != run_id:
        refuse('the data directory belongs to another run')
    if Path(config['run_dir']).resolve() != path.parent:
        refuse('the manifest location does not match its run directory')
    return config


def mysql_command(database=None):
    args = [os.getenv('MYSQL_BIN', 'mysql'), '--no-defaults', '--protocol=TCP',
            '-h', os.getenv('DB_HOST', '127.0.0.1'), '-P', os.getenv('DB_PORT', '0'),
            '-u', os.getenv('DB_USER', 'root'), '--default-character-set=utf8mb4',
            '--batch', '--raw', '--skip-column-names']
    if database:
        args.append(database)
    return args


def raw_mysql(sql, database=None):
    return subprocess.run(mysql_command(database), input=sql, text=True, capture_output=True, encoding='utf-8', timeout=30)


def assert_isolated():
    config = load_environment()
    result = raw_mysql("SELECT JSON_OBJECT('uuid',@@server_uuid,'port',@@port,'data',@@datadir)")
    if result.returncode:
        refuse('cannot verify the owned MySQL instance')
    actual = json.loads(result.stdout.strip())
    if actual['uuid'] != config['server_uuid'] or actual['port'] != config['port']:
        refuse('MySQL server identity differs from the manifest')
    if Path(actual['data']).resolve() != Path(config['data_dir']).resolve():
        refuse('MySQL is using a different data directory')
    return config


def assert_http_target(url):
    config = assert_isolated()
    if url not in config['app_urls'] or not url.startswith('http://127.0.0.1:'):
        refuse('HTTP target is outside this isolated run')
    challenge=secrets.token_hex(16)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):
            return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    try:
        with opener.open(url+'/__member_c_test_identity?challenge='+challenge,timeout=5) as response:
            identity=json.load(response)
        pid=identity['pid']; database=identity['database']; server=identity['server_uuid']; variant=identity['variant']
        message=f'{challenge}\n{pid}\n{database}\n{server}\n{variant}'
        signature=hmac.new(config['token'].encode(),message.encode(),hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature,identity['signature']):
            refuse('the PHP ownership signature is invalid')
        if (pid != config['php_pids'][url] or database != config['database']
                or server != config['server_uuid'] or variant != config['variants'][url]):
            refuse('the live PHP process/configuration is not owned by this run')
    except (OSError,ValueError,KeyError,TypeError) as error:
        refuse('cannot identify the live PHP service')
    return config


def owned_directory(key):
    config=load_environment()
    names={'session_dir':'sessions','rate_dir':'rate-limit'}
    directory=Path(config[key]).resolve()
    expected=(Path(config['run_dir'])/names[key]).resolve()
    if directory != expected or not directory.is_relative_to(Path(config['run_dir']).resolve()) or not directory.is_dir():
        refuse('filesystem state directory is not owned by this run')
    if key == 'session_dir':
        if Path(os.getenv('PHP_SESSION_DIR','')).resolve() != directory:
            refuse('PHP_SESSION_DIR differs from the run-local directory')
        if Path(os.getenv('PHP_BIN','')).resolve() != Path(config['php_bin']).resolve():
            refuse('PHP_BIN differs from the owned test executable')
    return directory


def session_file(session_id):
    directory=owned_directory('session_dir')
    if not re.fullmatch(r'[A-Za-z0-9,-]{1,128}',session_id):
        refuse('invalid session identifier')
    path=directory/('sess_'+session_id)
    if path.is_symlink():
        refuse('session file is a symbolic link')
    return path


def reset_rate_limits():
    directory = owned_directory('rate_dir')
    for path in directory.glob('*.json'):
        if re.fullmatch(r'[a-f0-9]{64}\.json',path.name) and path.is_file() and not path.is_symlink():
            path.unlink()


@contextmanager
def probe_database():
    from database_test import query
    config = assert_isolated()
    name = 'member_c_probe_' + config['run_id'] + '_' + uuid.uuid4().hex[:12]
    query(f'CREATE DATABASE `{name}`', database=False)
    try:
        yield name
    finally:
        assert_isolated()
        query(f'DROP DATABASE `{name}`', database=False)


@contextmanager
def unavailable_user_table():
    from database_test import query
    assert_isolated()
    # Both names are fixed and local to the run's schema. Never overwrite a
    # leftover probe; an interrupted test must be inspected or discarded.
    query('RENAME TABLE `user` TO `user_auth_probe`')
    try:
        yield
    finally:
        assert_isolated()
        query('RENAME TABLE `user_auth_probe` TO `user`')
