"""Read and validate the supported team SQL in one statement pass.

Unsupported DDL is an error. This module has no PowerDesigner/XML dependency
and never writes files or changes an input schema during validation.
"""
import copy
import hashlib
from functools import lru_cache
from pathlib import Path
import re

from artifact_io import ROOT
from model_rules import ADDRESS_IMMUTABILITY_COMMENT, address_trigger
from sql_utils import parts, sql_space, statements, tokens

LEGACY_SOURCE = ROOT / 'docs/member-b/history/2026-12-03/online_shopping.sql'
LEGACY_SHA256_LF = 'f3186c48465cf9c8350066a1fe46725741168d4ee9de934e67b638a483e33955'
SIGNATURES = {
    'legacy67': dict(tables=11, columns=67, foreign_keys=16, unique_keys=10, checks=12, indexes=7, views=2, triggers=0),
    'selected3nf': dict(tables=11, columns=64, foreign_keys=14, unique_keys=7, checks=12, indexes=7, views=2, triggers=1),
}
IDENT = r'(?:[A-Za-z_]\w*|`[A-Za-z_]\w*`)'
def _pattern(expression):
    return re.compile(expression.replace(' ', r'\s+'), re.S | re.I)


TABLE = _pattern(rf"CREATE TABLE\s+({IDENT})\s*\((.*)\)\s*ENGINE\s*=\s*InnoDB(?:\s+COMMENT\s*=\s*('(?:[^'\\]|\\.|'')*'))?")
COLUMN = _pattern(rf"({IDENT})\s+((?:INT|TINYINT|DATETIME|TEXT|VARCHAR\s*\(\s*\d+\s*\)|DECIMAL\s*\(\s*\d+\s*,\s*\d+\s*\)|ENUM\s*\((?:[^'()]|'(?:[^'\\]|\\.|'')*')*\)))(.*)")
ALTER = _pattern(rf'ALTER TABLE\s+({IDENT})\s+(.+)')
PRIMARY = _pattern(r'ADD PRIMARY KEY\s*\(([^)]+)\)')
IDENTITY = _pattern(rf'MODIFY\s+({IDENT})\s+INT NOT NULL AUTO_INCREMENT')
UNIQUE = _pattern(rf'ADD CONSTRAINT\s+({IDENT})\s+UNIQUE\s*\(([^)]+)\)')
FOREIGN = _pattern(rf'ADD CONSTRAINT\s+({IDENT})\s+FOREIGN KEY\s*\(([^)]+)\)\s+REFERENCES\s+({IDENT})\s*\(([^)]+)\)(?:\s+ON DELETE\s+(CASCADE|RESTRICT|NO ACTION))?')
CHECK = _pattern(rf'ADD CONSTRAINT\s+({IDENT})\s+CHECK\s*\((.*)\)')
INDEX = _pattern(rf'CREATE INDEX\s+({IDENT})\s+ON\s+({IDENT})\s*\(([^)]+)\)')
VIEW = _pattern(rf'CREATE VIEW\s+({IDENT})\s+AS\s+(.+)')
TRIGGER = _pattern(rf'CREATE TRIGGER\s+({IDENT})\s+(BEFORE|AFTER)\s+(UPDATE|INSERT|DELETE)\s+ON\s+({IDENT})\s+FOR EACH ROW\s+BEGIN\b.*\bEND')


def code(text):
    if not re.fullmatch(IDENT, text) or len(text.strip('`'))>64:
        raise ValueError('Invalid identifier: '+text)
    return text.strip('`')


def names(text):
    return [code(item) for item in parts(text)]


def inventory(schema):
    return dict(tables=len(schema['tables']), columns=sum(len(t['columns']) for t in schema['tables'].values()),
                foreign_keys=len(schema['references']), unique_keys=sum(len(t['keys'])-1 for t in schema['tables'].values()),
                checks=sum(len(t['checks']) for t in schema['tables'].values()), indexes=len(schema['indexes']),
                views=len(schema['views']), triggers=len(schema['triggers']))


def variant(schema):
    counts = inventory(schema)
    for name, signature in SIGNATURES.items():
        if counts == signature:
            return name
    raise ValueError(f'Unexpected schema contract: {counts}')


def unique(items, label):
    if len(items) != len(set(items)):
        raise ValueError('Duplicate '+label+' names')


def validate_schema(schema, expected_variant=None):
    actual = variant(schema)
    if expected_variant is not None and actual != expected_variant:
        raise ValueError(f'Unexpected schema contract: {actual}; expected {expected_variant}')
    tables, columns = schema['tables'], {}
    expected_tables = {'user','category','product','address','order','order_item','payment','favorite','cart','complaint','notice'}
    if set(tables) != expected_tables:
        raise ValueError('Unexpected table names in the team contract')
    if {v['name'] for v in schema['views']} != {'v_product_browse','v_order_summary'}:
        raise ValueError('Unexpected view names in the team contract')
    constraints = []
    for name, table in tables.items():
        if code(name) != table['name']:
            raise ValueError('Table name mismatch: '+name)
        fields = table['columns']
        unique([c['name'] for c in fields], 'column in '+name)
        columns[name] = {c['name']: c for c in fields}
        for c in fields:
            if code(c['name'])!=c['name']:raise ValueError('Invalid column identifier')
            _datatype(c['type'])
            if type(c['mandatory']) is not bool or type(c['identity']) is not bool:
                raise ValueError('Invalid column flags: '+name+'.'+c['name'])
            if c['identity'] and (not c['mandatory'] or c['type'] != 'int'):
                raise ValueError('Invalid identity: '+name+'.'+c['name'])
        primary = [k for k in table['keys'] if k['primary']]
        if len(primary) != 1 or not table['keys'][0]['primary']:
            raise ValueError('Expected one leading primary key: '+name)
        unique([k['name'] for k in table['keys']], 'key in '+name)
        for key in table['keys']:
            if type(key['primary']) is not bool:raise ValueError('Invalid primary-key flag')
            code(key['name'])
            _columns_exist(key['columns'], columns[name], 'key '+key['name'])
            if key['primary'] and any(not columns[name][c]['mandatory'] for c in key['columns']):
                raise ValueError('Nullable primary key: '+name)
        identities = [c['name'] for c in fields if c['identity']]
        if len(identities) > 1 or any(not any(k['columns'][0] == c for k in table['keys']) for c in identities):
            raise ValueError('Identity must lead a key: '+name)
        constraints.extend(c['name'] for c in table['checks'])
    for label, items in [('FK',schema['references']),('index',schema['indexes']),('view',schema['views']),('trigger',schema['triggers'])]:
        unique([item['name'] for item in items], label)
        for item in items:
            code(item['name'])
    constraints.extend(r['name'] for r in schema['references'])
    unique(constraints, 'CHECK/FK constraint')
    for r in schema['references']:
        if r['parent'] not in tables or r['child'] not in tables:
            raise ValueError('Unknown FK table: '+r['name'])
        _columns_exist(r['parent_columns'], columns[r['parent']], 'FK parent '+r['name'])
        _columns_exist(r['child_columns'], columns[r['child']], 'FK child '+r['name'])
        if len(r['parent_columns']) != len(r['child_columns']):
            raise ValueError('FK tuple length mismatch: '+r['name'])
        if not any(k['columns'] == r['parent_columns'] for k in tables[r['parent']]['keys']):
            raise ValueError('FK target is not a unique key: '+r['name'])
        if any(columns[r['parent']][p]['type'] != columns[r['child']][c]['type'] for p,c in zip(r['parent_columns'],r['child_columns'])):
            raise ValueError('FK type mismatch: '+r['name'])
        if r['delete'] not in {'RESTRICT','CASCADE'}:
            raise ValueError('Unsupported FK action: '+r['name'])
    for index in schema['indexes']:
        if index['table'] not in tables:
            raise ValueError('Unknown index table: '+index['name'])
        _columns_exist(index['columns'], columns[index['table']], 'index '+index['name'])
    for trigger in schema['triggers']:
        if (trigger['name'],trigger['table'],trigger['time'],trigger['event']) != ('trg_address_immutable','address','Before','Update'):
            raise ValueError('Invalid trigger target/event: '+trigger['name'])
    for table, name in [('order','buyer_id'),('complaint','order_id'),('complaint','complainant_id')]:
        if (name in columns[table]) != (actual == 'legacy67'):
            raise ValueError('Unexpected ownership column: '+table+'.'+name)
    return schema


def _columns_exist(names_, columns, label):
    if not names_ or len(names_) != len(set(names_)) or any(c not in columns for c in names_):
        raise ValueError('Invalid columns for '+label)


def _literal(text):
    # SQL-standard doubled quotes plus the MySQL escapes used in comments.
    return re.sub(r"\\(.)", lambda m: {'n':'\n','r':'\r','t':'\t','0':'\0'}.get(m[1],m[1]), text[1:-1].replace("''", "'"))


@lru_cache(maxsize=256)
def _datatype(datatype):
    if datatype in {'int','tinyint','datetime','text'}:return
    if match:=re.fullmatch(r'varchar\((\d+)\)',datatype):
        if 1<=int(match[1])<=65535:return
    elif match:=re.fullmatch(r'decimal\((\d+),(\d+)\)',datatype):
        precision,scale=map(int,match.groups())
        if 1<=precision<=65 and 0<=scale<=min(precision,30):return
    elif datatype.startswith('enum(') and datatype.endswith(')'):
        values=parts(datatype[5:-1])
        if len(values)>65535:raise ValueError('Too many ENUM values')
        decoded=[]
        for text in values:
            pieces=list(tokens(text))
            if len(pieces)!=1 or pieces[0].kind!='string' or not text.startswith("'"):
                raise ValueError('ENUM values must be quoted strings')
            decoded.append(_literal(text))
        unique(decoded,'ENUM value')
        return
    raise ValueError('Unsupported or invalid MySQL datatype: '+datatype)


def _column(text):
    match = COLUMN.fullmatch(text)
    if not match:
        raise ValueError('Unsupported column: '+text)
    name, datatype, tail = match.groups()
    field = dict(name=code(name), type=''.join(t.text.lower() if t.kind == 'word' else t.text for t in tokens(datatype)),
                 mandatory=False, identity=False, default=None, comment='')
    _datatype(field['type'])
    attrs, seen, i = list(tokens(tail)), set(), 0
    while i < len(attrs):
        t = attrs[i]; kind = t.text.upper()
        if kind == 'NOT' and i+1 < len(attrs) and attrs[i+1].text.upper() == 'NULL':
            key='null';field['mandatory']=True;i+=2
        elif kind == 'NULL':
            key='null';i+=1
        elif kind in {'DEFAULT','COMMENT'} and i+1 < len(attrs):
            key=kind;value=attrs[i+1]
            if kind == 'COMMENT':
                if value.kind != 'string' or not value.text.startswith("'"):
                    raise ValueError('Invalid column comment')
                field['comment']=_literal(value.text)
            elif value.kind not in {'string','number'} and value.text.upper() not in {'NULL','CURRENT_TIMESTAMP'}:
                raise ValueError('Unsupported column default: '+value.text)
            else:
                field['default']=value.text.upper() if value.kind == 'word' else value.text
            i+=2
        else:
            raise ValueError('Unsupported column modifier: '+tail)
        if key in seen:
            raise ValueError('Duplicate column modifier: '+key)
        seen.add(key)
    if field['mandatory'] and field['default'] == 'NULL':
        raise ValueError('NOT NULL column has NULL default')
    return field


def parse_schema(source=None, *, expected_variant='selected3nf'):
    source = Path(source) if source is not None else ROOT/'sql/online_shopping.sql'
    payload=source.read_bytes().replace(b'\r\n',b'\n')
    try:label=source.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:label=str(source)
    schema=copy.deepcopy(_parse_payload(payload))
    schema['source']=label
    if expected_variant is not None and schema['variant']!=expected_variant:
        raise ValueError(f"Unexpected schema contract: {schema['variant']}; expected {expected_variant}")
    return schema


@lru_cache(maxsize=4)
def _parse_payload(payload):
    # Cache by the complete normalized bytes, never mtime. Only deep copies
    # leave this module, so one consumer cannot contaminate a later parse.
    schema=dict(sha256=hashlib.sha256(payload).hexdigest(),tables={},references=[],indexes=[],views=[],triggers=[])
    columns={};database=None
    for statement in statements(payload.decode('utf-8-sig')):
        if match := TABLE.fullmatch(statement):
            name, body, comment = match.groups();name=code(name)
            if name in schema['tables']:raise ValueError('Duplicate table: '+name)
            fields=[_column(c) for c in parts(body)]
            unique([c['name'] for c in fields], 'column in '+name)
            columns[name]={c['name']:c for c in fields}
            schema['tables'][name]=dict(name=name,comment=_literal(comment) if comment else '',columns=fields,keys=[],checks=[])
        elif match := ALTER.fullmatch(statement):
            name=code(match[1])
            if name not in schema['tables']:raise ValueError('ALTER of unknown table: '+name)
            table=schema['tables'][name]
            for clause in parts(match[2]):
                if item := PRIMARY.fullmatch(clause):
                    if any(k['primary'] for k in table['keys']):raise ValueError('Duplicate primary key: '+name)
                    table['keys'].insert(0,dict(name='pk_'+name,columns=names(item[1]),primary=True))
                elif item := IDENTITY.fullmatch(clause):
                    column=columns[name].get(code(item[1]))
                    if column is None or column['identity'] or column['type']!='int' or not column['mandatory'] or column['default'] is not None or not table['keys']:
                        raise ValueError('Invalid identity ALTER: '+clause)
                    column['identity']=True
                elif item := UNIQUE.fullmatch(clause):
                    table['keys'].append(dict(name=code(item[1]),columns=names(item[2]),primary=False))
                elif item := FOREIGN.fullmatch(clause):
                    schema['references'].append(dict(name=code(item[1]),child=name,child_columns=names(item[2]),parent=code(item[3]),parent_columns=names(item[4]),delete='CASCADE' if (item[5] or '').upper()=='CASCADE' else 'RESTRICT'))
                elif item := CHECK.fullmatch(clause):
                    parts(item[2])  # also reject unbalanced CHECK parentheses
                    table['checks'].append(dict(name=code(item[1]),expression=sql_space(item[2])))
                else:raise ValueError('Unsupported ALTER clause: '+clause)
        elif match := INDEX.fullmatch(statement):
            schema['indexes'].append(dict(name=code(match[1]),table=code(match[2]),columns=names(match[3])))
        elif match := VIEW.fullmatch(statement):
            schema['views'].append(dict(name=code(match[1]),query=match[2].strip()))
        elif match := TRIGGER.fullmatch(statement):
            schema['triggers'].append(dict(name=code(match[1]),table=code(match[4]),time=match[2].title(),event=match[3].title(),sql=statement))
        elif control:=re.fullmatch(rf'CREATE DATABASE(?: IF NOT EXISTS)?\s+({IDENT})\s+CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci',sql_space(statement),re.I):
            if database is not None:raise ValueError('Multiple database declarations')
            database=code(control[1])
        elif control:=re.fullmatch(rf'USE\s+({IDENT})',sql_space(statement),re.I):
            if database!=code(control[1]):raise ValueError('USE does not match the declared database')
        elif re.fullmatch('SET NAMES utf8mb4',sql_space(statement),re.I):pass
        else:raise ValueError('Unsupported schema statement: '+statement[:120])
    schema['variant']=variant(schema)
    return validate_schema(schema)


def parse_legacy_schema():
    schema=parse_schema(LEGACY_SOURCE,expected_variant='legacy67')
    if schema['sha256'] != LEGACY_SHA256_LF:
        raise ValueError('The frozen d10b6f0 legacy SQL has changed')
    return schema


def normalized(schema):
    validate_schema(schema)
    alt=copy.deepcopy(schema)
    if variant(schema)=='selected3nf':
        return alt
    removals={'order':{'buyer_id'},'complaint':{'order_id','complainant_id'}}
    for name, fields in removals.items():
        alt['tables'][name]['columns']=[c for c in alt['tables'][name]['columns'] if c['name'] not in fields]
    for name in ['address','order','order_item']:
        alt['tables'][name]['keys']=[k for k in alt['tables'][name]['keys'] if k['name'] not in {'uq_address_owner','uq_order_buyer','uq_order_item_parent'}]
    alt['references']=[r for r in alt['references'] if r['name'] not in {'fk_order_buyer','fk_order_address_owner','fk_complaint_line','fk_complaint_buyer'}]
    alt['references'] += [dict(name='fk_order_address',child='order',child_columns=['address_id'],parent='address',parent_columns=['address_id'],delete='RESTRICT'),dict(name='fk_complaint_order_item',child='complaint',child_columns=['order_item_id'],parent='order_item',parent_columns=['order_item_id'],delete='RESTRICT')]
    alt['indexes']=[i for i in alt['indexes'] if i['name']!='idx_order_buyer_time']
    alt['indexes'].append(dict(name='idx_order_address_time',table='order',columns=['address_id','order_time']))
    alt['tables']['address']['comment']+='\n'+ADDRESS_IMMUTABILITY_COMMENT
    alt['triggers']=[dict(name='trg_address_immutable',table='address',time='Before',event='Update',sql=address_trigger())]
    view=next(v for v in alt['views'] if v['name']=='v_order_summary')
    view['query']="SELECT o.order_id,a.user_id AS buyer_id,o.address_id,o.status,o.order_time,\n       COUNT(oi.order_item_id) AS line_count,\n       COALESCE(SUM(oi.quantity*oi.unit_price),0.00) AS amount\nFROM `order` o JOIN address a ON a.address_id=o.address_id\nLEFT JOIN order_item oi ON oi.order_id=o.order_id\nGROUP BY o.order_id,a.user_id,o.address_id,o.status,o.order_time"
    alt['variant']='selected3nf'
    return validate_schema(alt,'selected3nf')
