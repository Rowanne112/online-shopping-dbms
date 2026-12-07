"""Export actual MySQL client output from an owned test instance.

The text files can be displayed in a browser for unedited evidence screenshots.
They are recorded CLI transcripts, not screenshots of a native MySQL GUI.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from test_environment import assert_isolated
from database_test import query
from fixture_queries import QUERIES


def main():
    config=assert_isolated()
    output=Path(config['run_dir'])/'evidence'
    output.mkdir(exist_ok=True)
    command=[os.environ['MYSQL_BIN'],'--no-defaults','--protocol=TCP','-h','127.0.0.1',
             '-P',str(config['port']),'-u',os.getenv('DB_USER','root'),
             '--default-character-set=utf8mb4','--table','--verbose','--verbose','--verbose',
             config['database']]
    def transcript(name,sql):
        result=subprocess.run(command,input=sql,text=True,capture_output=True,encoding='utf-8',check=True)
        (output/name).write_text(result.stdout+result.stderr,encoding='utf-8')
    tables=['user','category','product','address','order','order_item','payment','favorite','cart','complaint','notice']
    transcript('mysql-identity-and-counts.txt',
        'SELECT VERSION() AS mysql_version,DATABASE() AS isolated_database;\n'+
        ' UNION ALL '.join(f"SELECT '{name}' AS table_name,COUNT(*) AS row_count FROM `{name}`" for name in tables)+';')
    transcript('mysql-structure-core.txt','DESCRIBE `user`; DESCRIBE `order`; DESCRIBE order_item; DESCRIBE payment;')
    transcript('mysql-structure-ownership.txt','DESCRIBE address; DESCRIBE complaint; SHOW CREATE TABLE complaint;')
    transcript('mysql-all-metadata.txt',
        '\n'.join(f'SHOW CREATE TABLE `{name}`; SHOW INDEX FROM `{name}`;' for name in tables)+
        '\nSHOW CREATE VIEW v_product_browse; SHOW CREATE VIEW v_order_summary;'
        '\nSHOW CREATE TRIGGER trg_address_immutable;')
    transcript('mysql-selected-inventory.txt',
        "SELECT VERSION() AS mysql_version,DATABASE() AS isolated_database;"
        "SELECT 'tables' AS object_type,COUNT(*) AS object_count FROM information_schema.tables WHERE table_schema=DATABASE() AND table_type='BASE TABLE' "
        "UNION ALL SELECT 'columns',COUNT(*) FROM information_schema.columns c JOIN information_schema.tables t USING(table_schema,table_name) WHERE c.table_schema=DATABASE() AND t.table_type='BASE TABLE' "
        "UNION ALL SELECT constraint_type,COUNT(*) FROM information_schema.table_constraints WHERE constraint_schema=DATABASE() GROUP BY constraint_type "
        "UNION ALL SELECT 'explicit indexes',COUNT(DISTINCT table_name,index_name) FROM information_schema.statistics WHERE table_schema=DATABASE() AND LEFT(index_name,4)='idx_' "
        "UNION ALL SELECT 'views',COUNT(*) FROM information_schema.views WHERE table_schema=DATABASE() "
        "UNION ALL SELECT 'triggers',COUNT(*) FROM information_schema.triggers WHERE trigger_schema=DATABASE();")
    transcript('mysql-address-trigger.txt',
        "SELECT trigger_name,event_manipulation,event_object_table,action_timing,action_statement "
        "FROM information_schema.triggers WHERE trigger_schema=DATABASE()\\G\n"
        "SELECT o.order_id,a.user_id AS buyer_id FROM `order` o JOIN address a USING(address_id) ORDER BY o.order_id;"
        "SELECT c.complaint_id,oi.order_id,a.user_id AS complainant_id FROM complaint c "
        "JOIN order_item oi USING(order_item_id) JOIN `order` o ON o.order_id=oi.order_id "
        "JOIN address a USING(address_id) ORDER BY c.complaint_id;")
    transcript('mysql-primary-key-proof.txt',
        "SELECT table_name,constraint_name FROM information_schema.table_constraints "
        "WHERE constraint_schema=DATABASE() AND constraint_type='PRIMARY KEY' ORDER BY table_name;"
        "SELECT table_name,column_name,extra FROM information_schema.columns "
        "WHERE table_schema=DATABASE() AND extra LIKE '%auto_increment%' ORDER BY table_name;")
    transcript('mysql-invariants.txt',
        'SELECT * FROM v_order_summary ORDER BY order_id;'
        'SELECT COUNT(*) AS payment_amount_mismatches FROM payment p JOIN v_order_summary o USING(order_id) WHERE p.amount<>o.amount;'
        'SELECT COUNT(*) AS orders_before_product_listing FROM `order` o JOIN order_item oi USING(order_id) JOIN product p USING(product_id) WHERE o.order_time<p.post_time;')
    fixtures={name:dict(sql=sql,result=query(sql)[0]) for name,sql in QUERIES.items()}
    (output/'fixture-results.json').write_text(json.dumps(fixtures,indent=2),encoding='utf-8')
    imported=(Path(config['run_dir'])/'import.txt').read_text(encoding='utf-8')
    (output/'mysql-import-complete.txt').write_text(imported,encoding='utf-8')
    lines=imported.splitlines()
    (output/'mysql-import-excerpt.txt').write_text(
        'RECORDED MYSQL CLI IMPORT - FIRST 70 LINES\n'
        'Complete unedited output: mysql-import-complete.txt\n\n'+'\n'.join(lines[:70]),encoding='utf-8')
    print(output)


if __name__=='__main__':
    main()
