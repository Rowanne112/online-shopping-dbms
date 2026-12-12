"""Validate B's selected 3NF design and plan probes on a NEW owned MySQL instance.

No existing server is accepted. All mutations use the newly initialized instance;
the delivered team SQL/PHP and any XAMPP installation remain untouched.
"""
import argparse
import configparser
import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time
import uuid

from schema_contract import ROOT, LEGACY_SOURCE, parse_schema, parse_legacy_schema, inventory
from schema_sql import ddl, PROBES, SELECTED_PROBES
from artifact_io import publish
from sql_utils import fixture_columns, rebind_database


def group_fixture_rows(output, table_names):
    """Group typed JSON records without treating Unicode separators as newlines."""
    rows={name:[] for name in table_names}
    for row in output.split('\n'):
        if not row:continue
        value=json.loads(row)
        if not isinstance(value,list) or not value or value[0] not in rows:
            raise ValueError('Unexpected fixture row encoding')
        rows[value[0]].append(row)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mysql-bin', required=True, help='Directory containing mysql and mysqld')
    parser.add_argument('--instance-root', required=True, help='New, nonexistent ASCII path on Windows')
    parser.add_argument('--port', type=int, default=3327)
    parser.add_argument('--evidence-dir', default=str(ROOT/'docs/member-b/evidence/optimization'))
    args = parser.parse_args(argv)
    if not 1024 < args.port < 65536 or args.port == 3306:
        parser.error('Choose a nondefault unprivileged MySQL port.')
    schema = parse_schema()
    historical = parse_legacy_schema()
    source=(ROOT/'sql/online_shopping.sql').read_bytes().replace(b'\r\n',b'\n')
    legacy=LEGACY_SOURCE.read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(source).hexdigest()!=schema['sha256'] or hashlib.sha256(legacy).hexdigest()!=historical['sha256']:
        raise ValueError('SQL source changed during validation preflight')
    source=source.decode('utf-8-sig');legacy=legacy.decode('utf-8-sig')
    seeded=fixture_columns(source)
    if not set(schema['tables']).issubset(seeded):raise ValueError('Missing explicit fixture INSERT column lists')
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
    monitor_options = ['--no-monitor'] if os.name == 'nt' else []
    tests, plans = [], {}
    client_invocations=0
    process = None
    log = (instance/'server.log').open('w',encoding='utf-8')
    started = time.monotonic()

    def sql(statement, database=None, required=True, *, headers=False):
        nonlocal client_invocations
        if process is not None and process.poll() is not None:
            raise RuntimeError('Owned MySQL process has exited; refusing a new connection')
        command=[str(client),'--no-defaults','--protocol=TCP','--host=127.0.0.1',
                 '--port='+str(args.port),'--user=root','--connect-timeout=2',
                 '--default-character-set=utf8mb4','--batch','--raw',
                 '--column-names' if headers else '--skip-column-names']
        if database: command.append(database)
        client_invocations+=1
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
        init=subprocess.run([str(daemon),'--no-defaults',*monitor_options,'--initialize-insecure',
                             '--basedir='+str(binary.parent),'--datadir='+str(data)],
                            stdout=log,stderr=subprocess.STDOUT,env=env,creationflags=flags,timeout=60)
        if init.returncode: raise RuntimeError('Initialization failed; inspect the owned server.log.')
        process=subprocess.Popen([str(daemon),'--no-defaults',*monitor_options,'--basedir='+str(binary.parent),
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
        check('Oracle MySQL 8.0.31+ contract',version>=(8,0,31) and 'mariadb' not in identity['version'].lower())
        baseline_db='member_b_base_'+run
        normalized_db='member_b_3nf_'+run
        current_db='member_b_current_'+run
        sql(rebind_database(source,'online_shopping',current_db))
        sql(rebind_database(legacy,'online_shopping',baseline_db))
        sql(ddl(schema,normalized_db))
        inserts=[]
        for name,table in schema['tables'].items():
            cols=','.join('`'+c['name']+'`' for c in table['columns'])
            order=','.join('`'+c+'`' for c in table['keys'][0]['columns'])
            inserts.append(f'INSERT INTO `{name}` ({cols}) SELECT {cols} FROM `{current_db}`.`{name}` ORDER BY {order};')
        sql('START TRANSACTION;\n'+'\n'.join(inserts)+'\nCOMMIT;',normalized_db)
        def table_counts(database):
            fields=','.join(f"'{name}',(SELECT COUNT(*) FROM `{name}`)" for name in schema['tables'])
            return json.loads(sql('SELECT JSON_OBJECT('+fields+');',database).stdout)
        counts=table_counts(baseline_db)
        # Compare generated live definitions with C's authoritative import.
        templates = {
            'columns': "SELECT JSON_ARRAY(table_name,column_name,column_type,is_nullable,column_default,extra) FROM information_schema.columns WHERE table_schema='{db}' ORDER BY table_name,ordinal_position",
            'keys': "SELECT JSON_ARRAY(table_name,constraint_name,column_name,ordinal_position) FROM information_schema.key_column_usage WHERE constraint_schema='{db}' ORDER BY table_name,constraint_name,ordinal_position",
            'FK actions': "SELECT JSON_ARRAY(constraint_name,table_name,referenced_table_name,delete_rule,update_rule) FROM information_schema.referential_constraints WHERE constraint_schema='{db}' ORDER BY constraint_name",
            'CHECKs': "SELECT JSON_ARRAY(constraint_name,check_clause) FROM information_schema.check_constraints WHERE constraint_schema='{db}' ORDER BY constraint_name",
            'indexes': "SELECT JSON_ARRAY(table_name,index_name,seq_in_index,column_name,non_unique) FROM information_schema.statistics WHERE table_schema='{db}' AND LEFT(index_name,4)='idx_' ORDER BY table_name,index_name,seq_in_index",
            'views': "SELECT JSON_ARRAY(table_name,view_definition) FROM information_schema.views WHERE table_schema='{db}' ORDER BY table_name",
            'triggers': "SELECT JSON_ARRAY(trigger_name,event_manipulation,event_object_table,action_timing,action_statement) FROM information_schema.triggers WHERE trigger_schema='{db}' ORDER BY trigger_name",
        }
        for label,template in templates.items():
            live=sql(template.format(db=current_db)).stdout.replace(current_db,'SCHEMA')
            review=sql(template.format(db=normalized_db)).stdout.replace(normalized_db,'SCHEMA')
            check('review '+label+' match current C SQL',live==review)
        fixture_queries=[]
        for name,table in schema['tables'].items():
            # Fresh imports evaluate omitted CURRENT_TIMESTAMP defaults at
            # different instants. Every explicit fixture value is compared.
            retained=[c['name'] for c in table['columns'] if c['default']!='CURRENT_TIMESTAMP' or c['name'] in seeded[name]]
            cols=','.join('`'+c+'`' for c in retained)
            order=','.join('`'+c+'`' for c in table['keys'][0]['columns'])
            fixture_queries.append(f"SELECT JSON_ARRAY('{name}',{cols}) FROM `{name}` ORDER BY {order};")
        def fixture_rows(database):
            return group_fixture_rows(sql('\n'.join(fixture_queries),database).stdout,schema['tables'])
        old_rows,current_rows=fixture_rows(baseline_db),fixture_rows(current_db)
        for name in schema['tables']:
            check('retained fixture values match legacy '+name,old_rows[name]==current_rows[name])
        check('all eleven fixture row counts survive normalization',table_counts(normalized_db)==counts)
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
        for column in ['recipient','phone','region','street','postal_code']:
            rejects('byte-exact trailing space rejected in '+column,
                    f"UPDATE address SET `{column}`=CONCAT(`{column}`,' ') WHERE address_id=1;",1644)
        rejects('byte-exact recipient case change rejected',
                'UPDATE address SET recipient=UPPER(recipient) WHERE address_id=1;',1644)
        rejects('byte-exact recipient accent change rejected',
                "UPDATE address SET recipient=REPLACE(recipient,'e',CONVERT(0xC3A9 USING utf8mb4)) WHERE address_id=1;",1644)
        rejects('referenced address deletion remains blocked by FK','DELETE FROM address WHERE address_id=1;',1451)
        rejects('nonpositive price CHECK', 'UPDATE product SET price=0 WHERE product_id=1;',3819)
        rejects('NULL price rejected separately by NOT NULL','UPDATE product SET price=NULL WHERE product_id=1;',1048)
        rejects('quantity CHECK','UPDATE order_item SET quantity=0 WHERE order_item_id=1;',3819)
        rejects('one payment per order','INSERT INTO payment(order_id,amount) VALUES(1,1);',1062)
        rejects('orphan complaint rejected','UPDATE complaint SET order_item_id=2147483647 WHERE complaint_id=1;',1452)
        rejects('successful payment needs time and reference',"UPDATE payment SET status='success',paid_time=NULL,transaction_ref=NULL WHERE payment_id=1;",3819)
        e_files=sorted((ROOT/'sql/member_e').glob('[0-9][0-9]_*.sql'))
        if len(e_files)!=9:raise RuntimeError('Expected the merged nine E reports')
        actual_e=[];review_e=[]
        for file in e_files:
            query=file.read_text(encoding='utf-8')
            outputs=[]
            for database in [current_db,normalized_db]:
                result=sql('START TRANSACTION READ ONLY;\n'+query+'\nCOMMIT;',database,headers=True)
                outputs.append(result.stdout)
            check('E '+file.name+' matches current and review',outputs[0]==outputs[1])
            actual_e.append(outputs[0]);review_e.append(outputs[1])
        expected_e=(ROOT/'docs/member-e/seed-results.tsv').read_text(encoding='utf-8')
        check('all E headers, rows and ordering match published TSV',
              ''.join(actual_e)==expected_e and ''.join(review_e)==expected_e)
        for name,query in PROBES.items():
            plans[name]={'sql':query,'plan':json.loads(sql('EXPLAIN FORMAT=JSON '+query+';',baseline_db).stdout)}
        selected_history=SELECTED_PROBES['buyer_history']
        plans['normalized_buyer_history']={'sql':selected_history,
            'plan':json.loads(sql('EXPLAIN FORMAT=JSON '+selected_history+';',normalized_db).stdout)}
        analyze=sql('EXPLAIN ANALYZE '+PROBES['catalog_price']+';',baseline_db).stdout
        check('seven baseline plans plus normalized join plan captured',len(plans)==8)
        check('EXPLAIN ANALYZE executed an actual read query','actual time=' in analyze)
        record={'result':'PASS','tested_utc':datetime.now(timezone.utc).isoformat(),'mysql_version':identity['version'],
            'source':schema['source'],'source_sha256_lf':schema['sha256'],'historical_source':historical['source'],'historical_sha256_lf':historical['sha256'],'fixture_rows_per_table':counts,'fixture_total':sum(counts.values()),
            'tests':tests,'passed':len(tests),'normalized_explicit_indexes':index_count,'normalized_triggers':1,
            'plan_count':len(plans),'performance_scope':'Small course fixtures; plans/constraint behavior only. No production speedup or concurrency benchmark claimed.',
            'ownership':'New owned data directory/server UUID verified; Windows uses --no-monitor and cleanup stops only the owned process handle.',
            'fixture_comparison':'137 rows; omitted CURRENT_TIMESTAMP defaults are generated per import and excluded from cross-import value comparison.',
            'review_inventory':inventory(schema),'E_reports_matched':9,
            'mysql_client_invocations':client_invocations,
            'elapsed_seconds':round(time.monotonic()-started,3)}
    finally:
        try:
            if process is not None:
                if process.poll() is None:
                    process.terminate()
                    try:process.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        process.kill();process.wait(timeout=10)
                # Never reconnect as root for cleanup. The port may belong to a
                # different process after the owned server exits.
                deadline=time.monotonic()+5
                while True:
                    try:
                        with socket.create_connection(('127.0.0.1',args.port),timeout=.3):pass
                    except OSError:break
                    if time.monotonic()>deadline:
                        raise RuntimeError('Test port is still listening; no successful evidence is written and no unrelated process is stopped.')
                    time.sleep(.1)
        finally:
            log.close()
    record['owned_server_stopped']=True
    out=Path(args.evidence_dir).resolve();out.mkdir(parents=True,exist_ok=True)
    files={'explain-plans.json':json.dumps(plans,indent=2)+'\n',
           'catalog-explain-analyze.txt':analyze.rstrip()+'\n',
           'normalized-address-indexes.txt':address_indexes.rstrip()+'\n'}
    record['artifact_sha256']={name:hashlib.sha256(data.encode()).hexdigest() for name,data in files.items()}
    files['validation.json']=json.dumps(record,indent=2)+'\n'
    publish({out/name:data for name,data in files.items()})
    print(json.dumps({'result':record['result'],'mysql':record['mysql_version'],'passed':record['passed'],'fixture_total':record['fixture_total'],'plans':len(plans),'owned_server_stopped':True},indent=2))


if __name__=='__main__':
    main()
