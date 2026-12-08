"""Create an owned MySQL instance and fresh schema, then run real checks.

All runtime state stays outside the delivered files. --instance-root must be
a NEW empty location; on Windows choose an ASCII path such as C:/Temp/....
No existing MySQL instance is accepted. --keep leaves the owned services for
manual browser evidence; without it both services stop even when tests fail.
"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import time
import uuid
import shutil
import base64

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mysqld', required=True)
    parser.add_argument('--mysql', default='mysql')
    parser.add_argument('--php', default='php')
    parser.add_argument('--instance-root', required=True)
    parser.add_argument('--mysql-port', type=int, default=3318)
    parser.add_argument('--http-port', type=int, default=8098)
    parser.add_argument('--keep', action='store_true')
    args = parser.parse_args()
    for option in ['php','mysql','mysqld']:
        candidate=shutil.which(getattr(args,option))
        if candidate is None:
            parser.error(f'{option} executable was not found')
        setattr(args,option,str(Path(candidate).resolve()))
    if args.mysql_port == 3306 or not 1024 < args.mysql_port < 65536:
        parser.error('Use a nondefault MySQL port above 1024.')
    if not 1024 < args.http_port < 65533:
        parser.error('Use three HTTP ports above 1024.')
    for port in [args.mysql_port, args.http_port, args.http_port+1, args.http_port+2]:
        with socket.socket() as connection:
            connection.bind(('127.0.0.1', port))
    instance = Path(args.instance_root).resolve()
    if instance.exists():
        parser.error('instance-root already exists; refuse to reuse or delete it.')
    if os.name == 'nt' and not str(instance).isascii():
        parser.error('Use an ASCII instance-root for Windows MySQL.')
    run_id = uuid.uuid4().hex[:12]
    token = secrets.token_hex(32)
    run_dir = ROOT / '.local' / 'audit' / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    instance.mkdir(parents=True, exist_ok=False)
    data_dir = instance / 'data'
    owner = {'run_id':run_id, 'token':token}
    (instance/'member-c-test-owner.json').write_text(json.dumps(owner), encoding='utf-8')
    processes = []
    logs = []
    successful = False
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    root_env = os.environ.copy()
    root_env['MYSQL_PWD'] = ''

    def mysql(sql, database=None, required=True, verbose=False):
        command = [args.mysql,'--no-defaults','--protocol=TCP','-h','127.0.0.1',
                   '-P',str(args.mysql_port),'-u','root','--default-character-set=utf8mb4',
                   '--batch','--raw','--skip-column-names','--connect-timeout=2']
        if database:
            command.append(database)
        if verbose:
            command += ['--table','--verbose','--verbose','--verbose']
        result = subprocess.run(command,input=sql,text=True,capture_output=True,
                                encoding='utf-8',env=root_env,timeout=60)
        if required and result.returncode:
            raise RuntimeError(result.stderr)
        return result

    def launch(command, filename, env):
        log = (run_dir/filename).open('w',encoding='utf-8')
        logs.append(log)
        process = subprocess.Popen(command,cwd=ROOT,env=env,stdout=log,
                                   stderr=subprocess.STDOUT,creationflags=flags)
        processes.append(process)
        return process

    try:
        initialized = subprocess.run([args.mysqld,'--no-defaults','--initialize-insecure',
                                      '--datadir='+data_dir.as_posix(),'--console'],
                                     capture_output=True,text=True,encoding='utf-8',timeout=60)
        (run_dir/'mysql-initialize.txt').write_text(initialized.stdout+initialized.stderr,encoding='utf-8')
        if initialized.returncode:
            raise RuntimeError('MySQL initialization failed; see the run log.')
        # Windows otherwise adds a monitor whose termination can leave its
        # serving child alive. Keep the actual server in our Popen handle.
        monitor_options = ['--no-monitor'] if os.name == 'nt' else []
        server = launch([args.mysqld,'--no-defaults',*monitor_options,'--datadir='+data_dir.as_posix(),
                         '--bind-address=127.0.0.1','--port='+str(args.mysql_port),
                         '--mysqlx=OFF','--console'],'mysql-server.txt',root_env)
        deadline = time.monotonic()+30
        while True:
            if server.poll() is not None:
                raise RuntimeError('Owned MySQL process exited; see its log.')
            result = mysql('SELECT 1',required=False)
            if result.returncode == 0:
                break
            if time.monotonic() >= deadline:
                raise RuntimeError('Owned MySQL instance did not become ready.')
            time.sleep(.2)
        identity = json.loads(mysql("SELECT JSON_OBJECT('uuid',@@server_uuid,'port',@@port,"
                                    "'data',@@datadir,'version',VERSION())").stdout)
        version = tuple(map(int,re.match(r'(\d+)\.(\d+)\.(\d+)',identity['version']).groups()))
        if version < (8,0,31) or 'mariadb' in identity['version'].lower():
            raise RuntimeError('MySQL 8.0.31+ is required for the team contract.')
        if Path(identity['data']).resolve() != data_dir.resolve():
            raise RuntimeError('The ready server is not the newly owned instance.')
        database = 'member_c_test_'+run_id
        schema = (ROOT/'sql/online_shopping.sql').read_text(encoding='utf-8')
        imported = mysql(schema.replace('online_shopping',database),verbose=True)
        (run_dir/'import.txt').write_text(imported.stdout+imported.stderr,encoding='utf-8')
        app_user = 'member_c_app_'+run_id
        app_password = secrets.token_urlsafe(24)
        mysql(f"CREATE USER '{app_user}'@'localhost' IDENTIFIED BY '{app_password}'; "
              f"GRANT SELECT,INSERT,UPDATE,DELETE ON `{database}`.* TO '{app_user}'@'localhost';")
        session_dir = run_dir/'sessions'
        rate_dir = run_dir/'rate-limit'
        session_dir.mkdir()
        rate_dir.mkdir()
        extension = subprocess.run([args.php,'-r',"echo extension_loaded('mysqli')?'yes':'no';"],
                                   capture_output=True,text=True,check=True).stdout.strip()
        php_options = [] if extension == 'yes' else ['-d','extension_dir='+str(Path(args.php).resolve().parent/'ext'),'-d','extension=mysqli']
        urls = ['http://127.0.0.1:'+str(args.http_port+i) for i in range(3)]
        app_env = os.environ.copy()
        app_env.update(DB_HOST='127.0.0.1',DB_PORT=str(args.mysql_port),DB_NAME=database,
                       DB_USER=app_user,DB_PASSWORD=app_password,APP_ENV='demo',
                       LOGIN_RATE_LIMIT_DIR=str(rate_dir))
        app_env.pop('PHP_CLI_SERVER_WORKERS',None)
        payload=base64.b64encode(json.dumps(dict(token=token,server_uuid=identity['uuid'],
            db_config=(ROOT/'web/includes/db_config.php').as_posix())).encode()).decode()
        router=run_dir/'test-router.php'
        router.write_text('''<?php
$settings=json_decode(base64_decode('PAYLOAD'),true);
if (parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH) === '/__member_c_test_identity') {
    $challenge=$_GET['challenge'] ?? '';
    if (!is_string($challenge) || !preg_match('/\\A[a-f0-9]{32}\\z/',$challenge)) { http_response_code(400); exit; }
    $variant=getenv('MEMBER_C_TEST_VARIANT');
    $database=getenv('DB_NAME');
    $server=$settings['server_uuid'];
    if ($variant !== 'unconfigured') {
        require $settings['db_config'];
        $row=$conn->query('SELECT DATABASE() AS db,@@server_uuid AS uuid')->fetch_assoc();
        $database=$row['db']; $server=$row['uuid'];
    }
    $pid=getmypid();
    $signature=hash_hmac('sha256',implode("\\n",[$challenge,$pid,$database,$server,$variant]),$settings['token']);
    header('Content-Type: application/json');
    echo json_encode(['pid'=>$pid,'database'=>$database,'server_uuid'=>$server,'variant'=>$variant,'signature'=>$signature]);
    return true;
}
return false;
'''.replace('PAYLOAD',payload),encoding='utf-8')
        php_pids={}
        variants={}
        for i, url in enumerate(urls):
            env = app_env.copy()
            env['MEMBER_C_TEST_VARIANT']=['demo','production','unconfigured'][i]
            if i:
                env['APP_ENV'] = 'production'
            if i == 2:
                env['DB_USER']=''
                env['DB_PASSWORD']=''
            child = launch([args.php,*php_options,'-d','session.save_path='+str(session_dir),
                            '-d','display_errors=0','-S',url.removeprefix('http://'),'-t','web',str(router)],
                           f'php-{i}.txt',env)
            php_pids[url]=child.pid
            variants[url]=env['MEMBER_C_TEST_VARIANT']
            deadline = time.monotonic()+10
            while True:
                if child.poll() is not None:
                    raise RuntimeError('Owned PHP service exited; see its log.')
                try:
                    with socket.create_connection(('127.0.0.1',args.http_port+i),timeout=.2):
                        break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.1)
        config = dict(owner,host='127.0.0.1',port=args.mysql_port,database=database,
                      server_uuid=identity['uuid'],data_dir=str(data_dir),run_dir=str(run_dir),
                      session_dir=str(session_dir),rate_dir=str(rate_dir),app_urls=urls,
                      php_pids=php_pids,variants=variants,php_bin=args.php,php_options=php_options,
                      pids=[p.pid for p in processes],mysql_version=identity['version'],
                      started=datetime.now().astimezone().isoformat())
        manifest = run_dir/'environment.json'
        manifest.write_text(json.dumps(config,indent=2),encoding='utf-8')
        test_env = os.environ.copy()
        test_env.update(DB_HOST='127.0.0.1',DB_PORT=str(args.mysql_port),DB_NAME=database,
                        DB_USER='root',MYSQL_PWD='',MYSQL_BIN=args.mysql,PHP_BIN=str(Path(args.php).resolve()),
                        APP_URL=urls[0],PRODUCTION_APP_URL=urls[1],UNCONFIGURED_APP_URL=urls[2],
                        PHP_SESSION_DIR=str(session_dir),MEMBER_C_TEST_CONFIG=str(manifest),
                        MEMBER_C_TEST_TOKEN=token,MEMBER_C_TEST_ALLOW_MUTATION='1',
                        PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
        result = subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','*_test.py','-v'],
                                cwd=ROOT,env=test_env,capture_output=True,text=True,encoding='utf-8')
        (run_dir/'tests.txt').write_text(result.stdout+result.stderr,encoding='utf-8')
        print(result.stdout+result.stderr,flush=True)
        print('Run directory:',run_dir,flush=True)
        print('Manifest:',manifest,flush=True)
        print('Browser entry:',urls[0]+'/index.php',flush=True)
        if result.returncode:
            raise RuntimeError('Tests failed; inspect the recorded run.')
        successful = True
        return 0
    finally:
        cleanup_error = None
        if not (args.keep and successful):
            # Only retained process handles are stopped. Never reconnect as
            # root to a port for SHUTDOWN: its server could have changed.
            for process in reversed(processes):
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=10)
            if processes:
                with socket.socket() as connection:
                    connection.settimeout(.5)
                    if connection.connect_ex(('127.0.0.1',args.mysql_port)) == 0:
                        cleanup_error = RuntimeError('MySQL test port is still listening after cleanup; no other process was stopped.')
            # Retain data/log directories for diagnosis. Never reuse this
            # disposable instance; no recursive delete or shared-instance DROP.
        for log in logs:
            log.close()
        if cleanup_error is not None:
            raise RuntimeError('Isolated test cleanup failed.') from cleanup_error



if __name__ == '__main__':
    raise SystemExit(main())
