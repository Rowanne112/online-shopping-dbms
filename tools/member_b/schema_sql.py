"""Current 3NF review DDL and explicitly separated current/historical plan probes."""
import re
from build_models import ROOT, parse_schema, normalized
from model_rules import address_trigger


def ddl(schema, database):
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,63}', database):
        raise ValueError('Invalid review database name')
    lines = [
        '-- Member B integrated 3NF contract, for review on a NEW database only.',
        '-- Mirrors the current team schema; this creates a scratch copy, not a migration.',
        '-- MySQL 8.0.31+; the creating account needs DDL/TRIGGER privileges.',
        f'CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;',
        f'USE `{database}`;', 'SET NAMES utf8mb4;', '',
    ]
    for name, table in schema['tables'].items():
        cols = []
        for col in table['columns']:
            text = f"    `{col['name']}` {col['type']}" + (' NOT NULL' if col['mandatory'] else ' NULL')
            if col['default'] is not None:
                text += ' DEFAULT ' + col['default']
            cols.append(text)
        lines += [f'CREATE TABLE `{name}` (', ',\n'.join(cols), ') ENGINE=InnoDB;', '']
    # Keys precede identities, matching the course's ALTER TABLE requirement.
    for name, table in schema['tables'].items():
        cols = ','.join('`' + c + '`' for c in table['keys'][0]['columns'])
        lines.append(f'ALTER TABLE `{name}` ADD PRIMARY KEY ({cols});')
    for name, table in schema['tables'].items():
        for col in table['columns']:
            if col['identity']:
                lines.append(f"ALTER TABLE `{name}` MODIFY `{col['name']}` INT NOT NULL AUTO_INCREMENT;")
        for key in table['keys'][1:]:
            cols = ','.join('`' + c + '`' for c in key['columns'])
            lines.append(f"ALTER TABLE `{name}` ADD CONSTRAINT `{key['name']}` UNIQUE ({cols});")
    for ref in schema['references']:
        cc = ','.join('`' + c + '`' for c in ref['child_columns'])
        pc = ','.join('`' + c + '`' for c in ref['parent_columns'])
        action = ' ON DELETE CASCADE' if ref['delete'] == 'CASCADE' else ''
        lines.append(f"ALTER TABLE `{ref['child']}` ADD CONSTRAINT `{ref['name']}` FOREIGN KEY ({cc}) REFERENCES `{ref['parent']}` ({pc}){action};")
    for name, table in schema['tables'].items():
        for check in table['checks']:
            lines.append(f"ALTER TABLE `{name}` ADD CONSTRAINT `{check['name']}` CHECK ({check['expression']});")
    for index in schema['indexes']:
        cols = ','.join('`' + c + '`' for c in index['columns'])
        lines.append(f"CREATE INDEX `{index['name']}` ON `{index['table']}` ({cols});")
    for view in schema['views']:
        lines += ['', f"CREATE VIEW `{view['name']}` AS\n{view['query']};"]
    for trigger in schema.get('triggers', []):
        lines += ['', 'DELIMITER //', trigger['sql'] + '//', 'DELIMITER ;']
    return '\n'.join(lines) + '\n'


PROBES = {
    'catalog_price': 'SELECT product_id,title,price FROM product WHERE category_id=2 AND status=1 AND price BETWEEN 20 AND 150 ORDER BY price LIMIT 20',
    'recent_products': 'SELECT product_id,title,post_time FROM product WHERE status=1 ORDER BY post_time DESC,product_id DESC LIMIT 20',
    'title_prefix': "SELECT product_id,title FROM product WHERE title LIKE 'Note%'",
    'buyer_history': 'SELECT order_id,status,order_time FROM `order` WHERE buyer_id=2 ORDER BY order_time DESC,order_id DESC LIMIT 20',
    'order_reporting': "SELECT order_id,order_time FROM `order` WHERE status=2 AND order_time >= '2026-11-01' AND order_time < '2026-12-01' ORDER BY order_time",
    'payment_reporting': "SELECT payment_id,amount,paid_time FROM payment WHERE status='success' AND paid_time >= '2026-11-01' AND paid_time < '2026-12-01' ORDER BY paid_time",
    'recent_notices': 'SELECT notice_id,title FROM notice ORDER BY publish_time DESC,notice_id DESC LIMIT 10',
}

SELECTED_PROBES = dict(PROBES)
SELECTED_PROBES['buyer_history'] = 'SELECT o.order_id,o.order_time FROM address a JOIN `order` o ON o.address_id=a.address_id WHERE a.user_id=2 ORDER BY o.order_time DESC,o.order_id DESC LIMIT 20'


def write_review_files():
    out = ROOT / 'docs/member-b/sql'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'normalized_schema_review.sql').write_text(ddl(normalized(parse_schema()), 'member_b_normalized_review'), encoding='utf-8')
    lines = ['-- Read-only plan probes on the HISTORICAL 67-column schema only.',
             '-- Use only the archived 67-column schema; use selected_explain_probes.sql for the current schema.',
             '-- EXPLAIN only: these statements do not run the SELECT workloads.',
             '-- These are index-design probes, not Member E\'s nine-query submission.', '']
    for name, sql in PROBES.items():
        lines += ['-- ' + name, 'EXPLAIN FORMAT=JSON ' + sql + ';', '']
    (out / 'explain_probes.sql').write_text('\n'.join(lines).rstrip() + '\n', encoding='utf-8')
    selected = ['-- Read-only plan probes for the SELECTED 3NF schema.',
                '-- Select the integrated or review 3NF database before sourcing this file.',
                '-- These EXPLAIN statements are index probes, not Member E\'s query demo.', '']
    for name, sql in SELECTED_PROBES.items():
        selected += ['-- '+name, 'EXPLAIN FORMAT=JSON '+sql+';', '']
    (out / 'selected_explain_probes.sql').write_text('\n'.join(selected).rstrip()+'\n',encoding='utf-8')
    print('Wrote selected review DDL and separate baseline/selected read-only probes.')


if __name__ == '__main__':
    write_review_files()
