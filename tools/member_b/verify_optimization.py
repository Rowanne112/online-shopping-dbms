"""Validate B's selected 3NF design and plan probes on a NEW owned MySQL instance.

No existing server is accepted. All mutations use the newly initialized instance;
the delivered team SQL/PHP and any XAMPP installation remain untouched.
"""
import argparse
import configparser
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time
import uuid

from build_models import ROOT, parse_schema, normalized
from schema_sql import ddl, PROBES, SELECTED_PROBES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mysql-bin', required=True, help='Directory containing mysql and mysqld')
    parser.add_argument('--instance-root', required=True, help='New, nonexistent ASCII path on Windows')
    parser.add_argument('--port', type=int, default=3327)
    parser.add_argument('--evidence-dir', default=str(ROOT/'docs/member-b/evidence/optimization'))
    args = parser.parse_args()
    if not 1024 < args.port < 65536 or args.port == 3306:
        parser.error('Choose a nondefault unprivileged MySQL port.')
    instance = Path(args.instance_root).resolve()
    if instance.exists():
        parser.error('Refuse to reuse, clear or delete an existing instance-root.')
    if os.name == 'nt' and not str(instance).isascii():
        parser.error('Windows MySQL requires an ASCII instance-root for this runner.')
    binary = Path(args.mysql_bin).resolve()
    suffix = '.exe' if os.name == 'nt' else ''
    client, daemon = binary/('mysql'+suffix), binary/('mysqld'+suffix)
    if not client.is_file() or not daemon.is_file():
        parser.error('mysql and mysqld must exist in --mysql-bin.')
    with socket.socket() as reserved:
        reserved.bind(('127.0.0.1', args.port))
    instance.mkdir(parents=True, exist_ok=False)
    run = uuid.uuid4().hex[:12]
    (instance/'member-b-owner.json').write_text(json.dumps({'run_id':run,'purpose':'isolated optimization validation'}),encoding='utf-8')
    data = instance/'data'
    env = os.environ.copy(); env['MYSQL_PWD'] = ''
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    tests, plans = [], {}
    process = None
    owned_identity_confirmed = False
    log = (instance/'server.log').open('w',encoding='utf-8')
    started = time.monotonic()

    def sql(statement, database=None, required=True):
        command=[str(client),'--no-defaults','--protocol=TCP','--host=127.0.0.1',
                 '--port='+str(args.port),'--user=root','--connect-timeout=2',
                 '--default-character-set=utf8mb4','--batch','--raw','--skip-column-names']
        if database: command.append(database)
        result=subprocess.run(command,input=statement,text=True,capture_output=True,
                              encoding='utf-8',env=env,timeout=30,creationflags=flags)
        if required and result.returncode:
            raise RuntimeError(result.stderr)
        return result

    def check(name, condition):
        if not condition: raise AssertionError(name)
        tests.append({'name':name,'result':'PASS'})

    def rejects(name, statement, code):
        result=sql(statement, normalized_db, required=False)
        check(name, result.returncode != 0 and re.search(r'ERROR '+str(code)+r'\b',result.stderr) is not None)

    try:
        init=subprocess.run([str(daemon),'--no-defaults','--initialize-insecure',
                             '--basedir='+str(binary.parent),'--datadir='+str(data)],
                            stdout=log,stderr=subprocess.STDOUT,env=env,creationflags=flags,timeout=60)
        if init.returncode: raise RuntimeError('Initialization failed; inspect the owned server.log.')
        process=subprocess.Popen([str(daemon),'--no-defaults','--basedir='+str(binary.parent),
            '--datadir='+str(data),'--port='+str(args.port),'--bind-address=127.0.0.1',
            '--mysqlx=0','--sql-mode=STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION',
            '--log-error='+str(instance/'mysql-error.log')],stdout=log,stderr=subprocess.STDOUT,
            env=env,creationflags=flags)
        deadline=time.monotonic()+30
        while True:
            if process.poll() is not None: raise RuntimeError('Owned MySQL process exited.')
            if sql('SELECT 1;',required=False).returncode==0:break
            if time.monotonic()>deadline:raise RuntimeError('Owned server did not become ready.')
            time.sleep(.2)
        identity=json.loads(sql("SELECT JSON_OBJECT('uuid',@@server_uuid,'data',@@datadir,'version',VERSION(),'port',@@port);").stdout)
        server_config=configparser.ConfigParser()
        with (data/'auto.cnf').open(encoding='utf-8-sig') as config_file:
            server_config.read_file(config_file)
        expected_uuid=server_config['auto']['server-uuid']
        version=tuple(map(int,re.match(r'(\d+)\.(\d+)\.(\d+)',identity['version']).groups()))
        check('owned server identity and data directory',Path(identity['data']).resolve()==data.resolve() and int(identity['port'])==args.port and identity['uuid']==expected_uuid and process.poll() is None)
        owned_identity_confirmed = True
        check('Oracle MySQL 8.0.31+ contract',version>=(8,0,31) and 'mariadb' not in identity['version'].lower())
        baseline_db='member_b_base_'+run
        normalized_db='member_b_3nf_'+run
        source=(ROOT/'sql/online_shopping.sql').read_text(encoding='utf-8-sig')
        sql(source.replace('online_shopping',baseline_db))
        schema=normalized(parse_schema())
        sql(ddl(schema,normalized_db))
        for name,table in schema['tables'].items():
            cols=','.join('`'+c['name']+'`' for c in table['columns'])
            order=','.join('`'+c+'`' for c in table['keys'][0]['columns'])
            sql(f'INSERT INTO `{name}` ({cols}) SELECT {cols} FROM `{baseline_db}`.`{name}` ORDER BY {order};',normalized_db)
        counts={name:int(sql(f'SELECT COUNT(*) FROM `{name}`;',baseline_db).stdout) for name in schema['tables']}
        check('all eleven fixture row counts survive normalization',all(int(sql(f'SELECT COUNT(*) FROM `{name}`;',normalized_db).stdout)==count for name,count in counts.items()))
        check('normalized column count is 64',int(sql(f"SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='{normalized_db}' AND table_name IN ({','.join(repr(n) for n in schema['tables'])});").stdout)==64)
        check('fourteen normalized FKs',int(sql(f"SELECT COUNT(*) FROM information_schema.referential_constraints WHERE constraint_schema='{normalized_db}';").stdout)==14)
        check('twelve enforced CHECKs',int(sql(f"SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_schema='{normalized_db}' AND constraint_type='CHECK' AND enforced='YES';").stdout)==12)
        check('one address update trigger',int(sql(f"SELECT COUNT(*) FROM information_schema.triggers WHERE trigger_schema='{normalized_db}' AND event_object_table='address' AND action_timing='BEFORE' AND event_manipulation='UPDATE';").stdout)==1)
        check('order buyer reconstruction matches all source rows',int(sql(f'SELECT COUNT(*) FROM `{baseline_db}`.`order` b LEFT JOIN `{normalized_db}`.`order` o ON o.order_id=b.order_id LEFT JOIN `{normalized_db}`.address a ON a.address_id=o.address_id WHERE o.order_id IS NULL OR a.user_id<>b.buyer_id;').stdout)==0)
        check('complaint reconstruction matches all source rows',int(sql(f'SELECT COUNT(*) FROM `{baseline_db}`.complaint b LEFT JOIN `{normalized_db}`.complaint c ON c.complaint_id=b.complaint_id LEFT JOIN `{normalized_db}`.order_item oi ON oi.order_item_id=c.order_item_id LEFT JOIN `{normalized_db}`.`order` o ON o.order_id=oi.order_id LEFT JOIN `{normalized_db}`.address a ON a.address_id=o.address_id WHERE c.complaint_id IS NULL OR oi.order_id<>b.order_id OR a.user_id<>b.complainant_id;').stdout)==0)
        address_indexes=sql(f"SELECT index_name,GROUP_CONCAT(column_name ORDER BY seq_in_index) FROM information_schema.statistics WHERE table_schema='{normalized_db}' AND table_name='address' GROUP BY index_name ORDER BY index_name;").stdout
        check('single user_id support index without redundant explicit copy',sum(line.split('\t')[1]=='user_id' for line in address_indexes.strip().splitlines())==1 and 'idx_address_user' not in address_indexes)
        index_count=int(sql(f"SELECT COUNT(DISTINCT table_name,index_name) FROM information_schema.statistics WHERE table_schema='{normalized_db}' AND index_name LIKE 'idx\\_%';").stdout)
        check('seven explicit workload indexes',index_count==7)
        rejects('reject changing the buyer through address ownership','UPDATE address SET user_id=3 WHERE address_id=1;',1644)
        rejects('reject modifying historical shipping details',"UPDATE address SET street='Different Road' WHERE address_id=1;",1644)
        sql("UPDATE address SET user_id=user_id,street=street WHERE address_id=1;",normalized_db)
        check('no-op address update remains valid',True)
        sql("START TRANSACTION; INSERT INTO address(user_id,recipient,phone,region,street,postal_code) VALUES(2,'Demo','13800000002','Demo region','New address','518000'); ROLLBACK;",normalized_db)
        check('replacement address can be inserted',True)
        rejects('referenced address deletion remains blocked by FK','DELETE FROM address WHERE address_id=1;',1451)
        rejects('nonpositive price CHECK', 'UPDATE product SET price=0 WHERE product_id=1;',3819)
        rejects('NULL price rejected separately by NOT NULL','UPDATE product SET price=NULL WHERE product_id=1;',1048)
        rejects('quantity CHECK','UPDATE order_item SET quantity=0 WHERE order_item_id=1;',3819)
        rejects('one payment per order','INSERT INTO payment(order_id,amount) VALUES(1,1);',1062)
        rejects('orphan complaint rejected','UPDATE complaint SET order_item_id=2147483647 WHERE complaint_id=1;',1452)
        rejects('successful payment needs time and reference',"UPDATE payment SET status='success',paid_time=NULL,transaction_ref=NULL WHERE payment_id=1;",3819)
        for name,query in PROBES.items():
            plans[name]={'sql':query,'plan':json.loads(sql('EXPLAIN FORMAT=JSON '+query+';',baseline_db).stdout)}
        selected_history=SELECTED_PROBES['buyer_history']
        plans['normalized_buyer_history']={'sql':selected_history,
            'plan':json.loads(sql('EXPLAIN FORMAT=JSON '+selected_history+';',normalized_db).stdout)}
        analyze=sql('EXPLAIN ANALYZE '+PROBES['catalog_price']+';',baseline_db).stdout
        check('seven baseline plans plus normalized join plan captured',len(plans)==8)
        check('EXPLAIN ANALYZE executed an actual read query','actual time=' in analyze)
        record={'result':'PASS','tested_utc':datetime.now(timezone.utc).isoformat(),'mysql_version':identity['version'],
            'source_sha256':parse_schema()['sha256'],'fixture_rows_per_table':counts,'fixture_total':sum(counts.values()),
            'tests':tests,'passed':len(tests),'normalized_explicit_indexes':index_count,'normalized_triggers':1,
            'plan_count':len(plans),'performance_scope':'Small course fixtures; plans/constraint behavior only. No production speedup or concurrency benchmark claimed.',
            'ownership':'A new owned data directory and server UUID were verified before importing or mutating.',
            'elapsed_seconds':round(time.monotonic()-started,3)}
    finally:
        if process is not None:
            # Windows mysqld can have a monitor parent and a serving child.
            # Shut down the identity-checked instance before waiting on its parent.
            if owned_identity_confirmed:
                try:
                    sql('SHUTDOWN;',required=False)
                except (OSError,subprocess.TimeoutExpired):
                    pass
            if process.poll() is None:
                try:
                    process.wait(timeout=15 if owned_identity_confirmed else .1)
                except subprocess.TimeoutExpired:
                    if os.name == 'nt':
                        subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],
                            capture_output=True,timeout=10,creationflags=flags)
                    else:
                        process.terminate()
                    try:process.wait(timeout=10)
                    except subprocess.TimeoutExpired:process.kill();process.wait(timeout=10)
            if owned_identity_confirmed:
                deadline=time.monotonic()+10
                while True:
                    try:
                        with socket.create_connection(('127.0.0.1',args.port),timeout=.3):
                            pass
                    except OSError:
                        break
                    if time.monotonic()>deadline:
                        raise RuntimeError('Owned MySQL port is still listening; no successful evidence will be written.')
                    time.sleep(.1)
        log.close()
    record['owned_server_stopped']=True
    out=Path(args.evidence_dir).resolve();out.mkdir(parents=True,exist_ok=True)
    (out/'explain-plans.json').write_text(json.dumps(plans,indent=2)+'\n',encoding='utf-8')
    (out/'catalog-explain-analyze.txt').write_text(analyze.rstrip()+'\n',encoding='utf-8')
    (out/'normalized-address-indexes.txt').write_text(address_indexes.rstrip()+'\n',encoding='utf-8')
    (out/'validation.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'result':record['result'],'mysql':record['mysql_version'],'passed':record['passed'],'fixture_total':record['fixture_total'],'plans':len(plans),'owned_server_stopped':True},indent=2))


if __name__=='__main__':
    main()
