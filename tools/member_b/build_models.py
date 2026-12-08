"""Build the Member B physical models from the team's SQL contract.

The small seed preserves PowerDesigner's installed DBMS reference and display
preferences. Complete the native PowerDesigner round trip with finalize_models.ps1.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
import time
import uuid
from pathlib import Path

from lxml import etree as E
from model_rules import ADDRESS_IMMUTABILITY_COMMENT, address_trigger

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "models/member-b"
WORK = ROOT / ".local/member-b"
NS = {"a": "attribute", "c": "collection", "o": "object"}


def parts(text: str) -> list[str]:
    """Split SQL lists without splitting an enum, decimal or quoted literal."""
    result, start, level, quote = [], 0, 0, None
    for i, ch in enumerate(text):
        if quote:
            if ch == quote and (i == 0 or text[i - 1] != "\\"):
                quote = None
        elif ch in "'\"`":
            quote = ch
        elif ch == "(":
            level += 1
        elif ch == ")":
            level -= 1
        elif ch == "," and level == 0:
            result.append(text[start:i].strip())
            start = i + 1
    result.append(text[start:].strip())
    return result


def names(text: str) -> list[str]:
    return [s.strip().strip("`") for s in text.split(",")]


LEGACY_SOURCE = ROOT / 'docs/member-b/history/2026-12-03/online_shopping.sql'
LEGACY_SHA256_LF = 'f3186c48465cf9c8350066a1fe46725741168d4ee9de934e67b638a483e33955'


def inventory(schema):
    return {
        'tables': len(schema['tables']),
        'columns': sum(len(t['columns']) for t in schema['tables'].values()),
        'foreign_keys': len(schema['references']),
        'unique_keys': sum(len(t['keys']) - 1 for t in schema['tables'].values()),
        'checks': sum(len(t['checks']) for t in schema['tables'].values()),
        'indexes': len(schema['indexes']), 'views': len(schema['views']),
        'triggers': len(schema['triggers']),
    }


def validate_schema(schema, expected_variant=None):
    counts = inventory(schema)
    signatures = {
        'legacy67': dict(tables=11, columns=67, foreign_keys=16, unique_keys=10, checks=12, indexes=7, views=2, triggers=0),
        'selected3nf': dict(tables=11, columns=64, foreign_keys=14, unique_keys=7, checks=12, indexes=7, views=2, triggers=1),
    }
    variant = next((name for name, required in signatures.items() if counts == required), None)
    if variant is None or (expected_variant is not None and variant != expected_variant):
        raise ValueError(f'Unexpected schema contract: {counts}; expected {expected_variant or "a supported contract"}')
    for label, items in [('FK', schema['references']), ('index', schema['indexes']), ('view', schema['views']), ('trigger', schema['triggers'])]:
        codes = [item['name'] for item in items]
        if len(codes) != len(set(codes)):
            raise ValueError('Duplicate ' + label + ' names')
    removed = [('order', 'buyer_id'), ('complaint', 'order_id'), ('complaint', 'complainant_id')]
    for table, name in removed:
        present = any(c['name'] == name for c in schema['tables'][table]['columns'])
        if present != (variant == 'legacy67'):
            raise ValueError(f'Unexpected ownership column: {table}.{name}')
    schema['variant'] = variant
    return schema


def parse_schema(source=None, *, expected_variant='selected3nf') -> dict:
    """Read the integrated SQL by default; read the frozen legacy input explicitly.

    This parser accepts the team's ALTER-staged SQL and B's generated review DDL.
    Unsupported inventory or duplicate declarations fail instead of being silently
    converted into a different design.
    """
    source = Path(source) if source is not None else ROOT / 'sql/online_shopping.sql'
    payload = source.read_bytes().replace(b'\r\n', b'\n')
    raw = payload.decode('utf-8-sig')
    ddl = raw.split('-- DEMO DATA ONLY:')[0]
    try:
        label = source.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        label = str(source)
    schema = {'source': label, 'sha256': hashlib.sha256(payload).hexdigest(), 'tables': {}, 'references': [], 'indexes': [], 'views': [], 'triggers': []}
    table_pattern = r"CREATE TABLE\s+`?(\w+)`?\s*\((.*?)\n\)\s*ENGINE\s*=\s*InnoDB(?:\s+COMMENT='((?:[^']|'')*)')?;"
    for match in re.finditer(table_pattern, ddl, re.S | re.I):
        name, body, comment = match.groups()
        table = {'name': name, 'comment': (comment or '').replace("''", "'"), 'columns': [], 'keys': [], 'checks': []}
        for col in parts(body):
            cm = re.fullmatch(r'`?(\w+)`?\s+((?:INT|TINYINT|DATETIME|TEXT|VARCHAR\(\d+\)|DECIMAL\(\d+,\d+\)|ENUM\([^\n]+?\)))(.*)', col, re.S | re.I)
            if not cm:
                raise ValueError('Unparsed column: ' + col)
            code, typ, tail = cm.groups()
            default = re.search(r"\bDEFAULT\s+('[^']*'|\w+)", tail, re.I)
            cmt = re.search(r"\bCOMMENT\s+'((?:[^']|'')*)'", tail, re.I)
            identity = bool(re.search(rf'ALTER TABLE `?{name}`? MODIFY `?{code}`? INT NOT NULL AUTO_INCREMENT', ddl, re.I))
            table['columns'].append({'name': code, 'type': typ.lower() if not typ.upper().startswith('ENUM') else 'enum' + typ[4:], 'mandatory': bool(re.search(r'\bNOT NULL\b', tail, re.I)), 'identity': identity, 'default': default.group(1) if default else None, 'comment': cmt.group(1).replace("''", "'") if cmt else ''})
        pk = re.search(rf'ALTER TABLE `?{name}`? ADD PRIMARY KEY \(([^)]+)\)', ddl, re.I)
        if not pk:
            raise ValueError('Missing PK: ' + name)
        table['keys'].append({'name': 'pk_' + name, 'columns': names(pk.group(1)), 'primary': True})
        for block in re.findall(rf'ALTER TABLE `?{name}`?\s+(.*?);', ddl, re.S | re.I):
            for clause in parts(block):
                uq = re.fullmatch(r'ADD CONSTRAINT `?(\w+)`? UNIQUE \(([^)]+)\)', clause, re.S | re.I)
                fk = re.fullmatch(r'ADD CONSTRAINT `?(\w+)`? FOREIGN KEY \(([^)]+)\)\s+REFERENCES `?(\w+)`?\s*\(([^)]+)\)(?: ON DELETE (CASCADE|RESTRICT|NO ACTION))?', clause, re.S | re.I)
                ck = re.fullmatch(r'ADD CONSTRAINT `?(\w+)`? CHECK\s*\((.*)\)', clause, re.S | re.I)
                if uq:
                    table['keys'].append({'name': uq[1], 'columns': names(uq[2]), 'primary': False})
                if fk:
                    schema['references'].append({'name': fk[1], 'child': name, 'child_columns': names(fk[2]), 'parent': fk[3], 'parent_columns': names(fk[4]), 'delete': 'CASCADE' if (fk[5] or '').upper() == 'CASCADE' else 'RESTRICT'})
                if ck:
                    table['checks'].append({'name': ck[1], 'expression': ' '.join(ck[2].split())})
        schema['tables'][name] = table
    for m in re.finditer(r'CREATE INDEX `?(\w+)`? ON `?(\w+)`?\s*\(([^)]+)\);', ddl, re.I):
        schema['indexes'].append({'name': m[1], 'table': m[2], 'columns': names(m[3])})
    for m in re.finditer(r'CREATE VIEW `?(\w+)`? AS\s*(.*?);', ddl, re.S | re.I):
        schema['views'].append({'name': m[1], 'query': m[2].strip()})
    pattern = r'(CREATE TRIGGER\s+`?(\w+)`?\s+(BEFORE|AFTER)\s+(UPDATE|INSERT|DELETE)\s+ON\s+`?(\w+)`?\s+FOR EACH ROW\s+BEGIN.*?\bEND)\s*//'
    for m in re.finditer(pattern, ddl, re.S | re.I):
        schema['triggers'].append({'name': m[2], 'table': m[5], 'time': m[3].title(), 'event': m[4].title(), 'sql': m[1]})
    return validate_schema(schema, expected_variant)


def parse_legacy_schema():
    schema = parse_schema(LEGACY_SOURCE, expected_variant='legacy67')
    if schema['sha256'] != LEGACY_SHA256_LF:
        raise ValueError('The frozen d10b6f0 legacy SQL has changed')
    return schema


def normalized(schema: dict) -> dict:
    validate_schema(schema)
    if schema['variant'] == 'selected3nf':
        return copy.deepcopy(schema)
    alt = copy.deepcopy(schema)
    removals = {"order": {"buyer_id"}, "complaint": {"order_id", "complainant_id"}}
    for table, cols in removals.items():
        t = alt["tables"][table]
        t["columns"] = [c for c in t["columns"] if c["name"] not in cols]
    # Redundant composite superkeys existed solely to support the old FKs.
    for table in ["address", "order", "order_item"]:
        alt["tables"][table]["keys"] = [k for k in alt["tables"][table]["keys"] if k["name"] not in {"uq_address_owner", "uq_order_buyer", "uq_order_item_parent"}]
    alt["references"] = [r for r in alt["references"] if r["name"] not in {"fk_order_buyer", "fk_order_address_owner", "fk_complaint_line", "fk_complaint_buyer"}]
    alt["references"] += [
        {"name": "fk_order_address", "child": "order", "child_columns": ["address_id"], "parent": "address", "parent_columns": ["address_id"], "delete": "RESTRICT"},
        {"name": "fk_complaint_order_item", "child": "complaint", "child_columns": ["order_item_id"], "parent": "order_item", "parent_columns": ["order_item_id"], "delete": "RESTRICT"},
    ]
    alt["indexes"] = [i for i in alt["indexes"] if i["name"] != "idx_order_buyer_time"]
    # InnoDB creates/reuses the user_id FK index; do not duplicate that index.
    alt["indexes"] += [{"name": "idx_order_address_time", "table": "order", "columns": ["address_id", "order_time"]}]
    alt["tables"]["address"]["comment"] += "\n" + ADDRESS_IMMUTABILITY_COMMENT
    alt["triggers"] = [{"name": "trg_address_immutable", "table": "address", "time": "Before", "event": "Update", "sql": address_trigger()}]
    alt["views"][1]["query"] = "SELECT o.order_id,a.user_id AS buyer_id,o.address_id,o.status,o.order_time,\n       COUNT(oi.order_item_id) AS line_count,\n       COALESCE(SUM(oi.quantity*oi.unit_price),0.00) AS amount\nFROM `order` o JOIN address a ON a.address_id=o.address_id\nLEFT JOIN order_item oi ON oi.order_id=o.order_id\nGROUP BY o.order_id,a.user_id,o.address_id,o.status,o.order_time"
    alt['variant'] = 'selected3nf'
    return validate_schema(alt, 'selected3nf')


class NativeModel:
    def __init__(self, seed: Path, schema: dict, alternative: bool):
        self.schema = schema
        self.alternative = alternative
        self.tree = E.parse(str(seed))
        self.model = self.tree.find(".//o:Model", NS)
        self.n = max(int(e.get("Id")[1:]) for e in self.tree.iter() if e.get("Id")) + 1
        self.stamp = str(int(time.time()))
        self.tables, self.columns, self.keys, self.refs = {}, {}, {}, {}
        for el in list(self.model):
            if E.QName(el).namespace == "collection" and E.QName(el).localname not in {"DBMS", "TargetModels"}:
                self.model.remove(el)
        self.set(self.model, "ObjectID", str(uuid.uuid4()).upper())
        self.set(self.model, "Name", "Online Shopping - " + ("Selected 3NF Physical Data Model" if alternative else "Historical 67-column Reference Model"))
        self.set(self.model, "Code", "online_shopping_3nf" if alternative else "online_shopping")
        self.set(self.model, "Comment", "Member B design. " + ("Selected 3NF design integrated through Member C PR #5. Byte-exact address strings match the current SQL; no retained-data database migration is performed by these tools. " if alternative else "Historical reference of frozen d10b6f0 SQL before 3NF integration. Order and Complaint retain two documented 3NF exceptions. ") + "Target runtime: MySQL 8.0.31+; installed DBMS template: MySQL 5.0. Review DDL and documented constraints define the selected design.")
        for tag in ["History", "PackageOptionsText"]:
            for el in self.model.findall("a:" + tag, NS):
                self.model.remove(el)
        for el in self.tree.findall(".//a:Creator", NS) + self.tree.findall(".//a:Modifier", NS):
            el.text = "Member B"

    def set(self, obj, name, text):
        el = obj.find("a:" + name, NS)
        if el is None:
            el = E.SubElement(obj, "{attribute}" + name)
        el.text = str(text)
        return el

    def collection(self, obj, name):
        return E.SubElement(obj, "{collection}" + name)

    def obj(self, parent, kind, name=None):
        el = E.SubElement(parent, "{object}" + kind, Id="o" + str(self.n))
        self.n += 1
        self.set(el, "ObjectID", str(uuid.uuid4()).upper())
        if name:
            self.set(el, "Name", name)
            self.set(el, "Code", name)
        self.set(el, "CreationDate", self.stamp)
        self.set(el, "ModificationDate", self.stamp)
        self.set(el, "Creator", "Member B")
        self.set(el, "Modifier", "Member B")
        return el

    def ref(self, parent, collection, kind, target):
        E.SubElement(self.collection(parent, collection), "{object}" + kind, Ref=target.get("Id"))

    def build(self):
        tabs = self.collection(self.model, "Tables")
        for name, data in self.schema["tables"].items():
            table = self.obj(tabs, "Table", name)
            self.tables[name] = table
            self.set(table, "Comment", data["comment"])
            self.set(table, "PhysicalOptions", "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci")
            if data["checks"]:
                self.set(table, "CheckConstraintName", data["checks"][0]["name"])
                self.set(table, "ServerCheckExpression", " AND ".join("(" + c["expression"] + ")" for c in data["checks"]))
                self.set(table, "Comment", data["comment"] + "\nNamed SQL CHECK constraints:\n" + "\n".join(c["name"] + ": " + c["expression"] for c in data["checks"]))
            cols = self.collection(table, "Columns")
            for c in data["columns"]:
                col = self.obj(cols, "Column", c["name"])
                self.columns[name, c["name"]] = col
                self.set(col, "DataType", c["type"])
                if c["type"].startswith("varchar"):
                    self.set(col, "Length", re.search(r"\d+", c["type"])[0])
                elif c["type"].startswith("decimal"):
                    length, precision = re.findall(r"\d+", c["type"])
                    self.set(col, "Length", length)
                    self.set(col, "Precision", precision)
                self.set(col, "Column.Mandatory", int(c["mandatory"]))
                if c["identity"]:
                    self.set(col, "Identity", 1)
                if c["default"] is not None:
                    self.set(col, "DefaultValue", c["default"])
                if c["comment"]:
                    self.set(col, "Comment", c["comment"])
            keycol = self.collection(table, "Keys")
            for k in data["keys"]:
                key = self.obj(keycol, "Key", k["name"])
                self.keys[name, tuple(k["columns"])] = key
                kc = self.collection(key, "Key.Columns")
                for c in k["columns"]:
                    E.SubElement(kc, "{object}Column", Ref=self.columns[name, c].get("Id"))
                if k["primary"]:
                    self.ref(table, "PrimaryKey", "Key", key)
            indexes = [i for i in self.schema["indexes"] if i["table"] == name]
            if indexes:
                ixcol = self.collection(table, "Indexes")
                for i in indexes:
                    ix = self.obj(ixcol, "Index", i["name"])
                    icc = self.collection(ix, "IndexColumns")
                    for c in i["columns"]:
                        ic = self.obj(icc, "IndexColumn")
                        self.ref(ic, "Column", "Column", self.columns[name, c])
                        self.ref(ic, "Elements", "Column", self.columns[name, c])
        refs = self.collection(self.model, "References")
        for data in self.schema["references"]:
            ref = self.obj(refs, "Reference", data["name"])
            self.refs[data["name"]] = ref
            self.set(ref, "ForeignKeyConstraintName", data["name"])
            one = any(set(k["columns"]).issubset(data["child_columns"]) for k in self.schema["tables"][data["child"]]["keys"])
            self.set(ref, "Cardinality", "0..1" if one else "0..*")
            self.set(ref, "UpdateConstraint", 1)
            self.set(ref, "DeleteConstraint", 2 if data["delete"] == "CASCADE" else 1)
            self.ref(ref, "ParentTable", "Table", self.tables[data["parent"]])
            self.ref(ref, "ChildTable", "Table", self.tables[data["child"]])
            self.ref(ref, "ParentKey", "Key", self.keys[data["parent"], tuple(data["parent_columns"])])
            joins = self.collection(ref, "Joins")
            for p, c in zip(data["parent_columns"], data["child_columns"]):
                join = self.obj(joins, "ReferenceJoin")
                self.ref(join, "Object1", "Column", self.columns[data["parent"], p])
                self.ref(join, "Object2", "Column", self.columns[data["child"], c])
        views = self.collection(self.model, "Views")
        for data in self.schema["views"]:
            view = self.obj(views, "View", data["name"])
            self.set(view, "View.SQLQuery", data["query"])
            self.set(view, "Comment", "Read model defined in the team SQL; totals are derived, never copied into the order header.")
        for data in self.schema.get('triggers', []):
            triggers = self.tables[data['table']].find('c:Triggers', NS)
            if triggers is None:
                triggers = self.collection(self.tables[data['table']], 'Triggers')
            trigger = self.obj(triggers, 'Trigger', data['name'])
            self.set(trigger, 'Time', data['time'])
            self.set(trigger, 'Event', data['event'])
            self.set(trigger, 'Text', data['sql'])
            self.set(trigger, 'Comment', 'Enforces immutable address values and ownership in the selected 3NF design; edits insert a new row.')

    def diagram(self, name: str, positions: dict, overview=False):
        diagrams = self.model.find("c:PhysicalDiagrams", NS)
        if diagrams is None:
            diagrams = self.collection(self.model, "PhysicalDiagrams")
        d = self.obj(diagrams, "PhysicalDiagram", name)
        preferences = (WORK / "pdm-display.txt").read_text(encoding="utf-8")
        preferences = re.sub(r"(?:Arial|新宋体|宋体),8,", "Times New Roman,10,", preferences)
        preferences = preferences.replace("Show Page Delimiter=Yes", "Show Page Delimiter=No")
        preferences = preferences.replace("Table.Columns._Columns=Stereotype DataType KeyIndicator", "Table.Columns._Columns=DataType KeyIndicator Mandatory")
        if overview:
            preferences = preferences.replace('Table.Columns._Filter="All Columns" PDMCOLNALL', 'Table.Columns._Filter="Key Columns" PDMCOLNKEY')
        self.set(d, "DisplayPreferences", preferences)
        self.set(d, "PaperSize", "(16535, 11693)")
        self.set(d, "PageOrientation", 2)
        self.set(d, "PageMargins", "((400,400), (400,400))")
        symbols, nodes, rects = self.collection(d, "Symbols"), {}, {}
        for name, (x, y) in positions.items():
            node = self.obj(symbols, "TableSymbol")
            count = len(self.schema["tables"][name]["columns"])
            width, height = (23000, 4200 + count * 1400)
            if overview:
                height = 7000
            rect = (x, y, x + width, y + height)
            rects[name] = rect
            self.set(node, "Rect", f"(({rect[0]},{rect[1]}), ({rect[2]},{rect[3]}))")
            self.set(node, "LineColor", 6579300)
            self.set(node, "FillColor", 16316664)
            self.set(node, "ShadowColor", 16777215)
            self.set(node, "BrushStyle", 0)
            self.set(node, "GradientFillMode", 0)
            self.set(node, "FontList", "\n".join(f"{key} 0 Times New Roman,10,{style}" for key, style in [("DISPNAME", "B"), ("Columns", "N"), ("TablePkColumns", "U"), ("TableFkColumns", "N"), ("LABL", "N")]))
            self.ref(node, "Object", "Table", self.tables[name])
            nodes[name] = node
        for i, data in enumerate(self.schema["references"]):
            p, c = data["parent"], data["child"]
            if p not in nodes or c not in nodes:
                continue
            sym = self.obj(symbols, "ReferenceSymbol")
            pr, cr = rects[p], rects[c]
            if p == c:
                points = [(pr[2], pr[1] + 1800), (pr[2] + 3500, pr[1] + 1800), (pr[2] + 3500, pr[3] - 1800), (pr[2], pr[3] - 1800)]
            elif abs(pr[0] - cr[0]) > abs(pr[1] - cr[1]):
                right = cr[0] > pr[0]
                start = (pr[2] if right else pr[0], (pr[1] + pr[3]) // 2)
                end = (cr[0] if right else cr[2], (cr[1] + cr[3]) // 2)
                mid = (start[0] + end[0]) // 2
                points = [start, (mid, start[1]), (mid, end[1]), end]
            else:
                below = cr[1] > pr[1]
                start = ((pr[0] + pr[2]) // 2, pr[3] if below else pr[1])
                end = ((cr[0] + cr[2]) // 2, cr[1] if below else cr[3])
                mid = (start[1] + end[1]) // 2
                points = [start, (start[0], mid), (end[0], mid), end]
            self.set(sym, "ListOfPoints", "(" + ",".join(f"({x},{y})" for x, y in points) + ")")
            xs, ys = zip(*points)
            self.set(sym, "Rect", f"(({min(xs)},{min(ys)}), ({max(xs)},{max(ys)}))")
            self.set(sym, "CornerStyle", 2)
            self.set(sym, "ArrowStyle", 1)
            self.set(sym, "LineColor", 6579300)
            self.set(sym, "FontList", "CENTER 0 Times New Roman,9,N\nSOURCE 0 Times New Roman,9,N\nDESTINATION 0 Times New Roman,9,N")
            self.ref(sym, "SourceSymbol", "TableSymbol", nodes[p])
            self.ref(sym, "DestinationSymbol", "TableSymbol", nodes[c])
            self.ref(sym, "Object", "Reference", self.refs[data["name"]])
        if self.model.find("c:DefaultDiagram", NS) is None:
            self.ref(self.model, "DefaultDiagram", "PhysicalDiagram", d)

    def save(self, path: Path):
        for el in self.tree.findall(".//a:History", NS):
            el.getparent().remove(el)
        for el in self.tree.findall(".//a:CreationDate", NS) + self.tree.findall(".//a:ModificationDate", NS):
            el.text = self.stamp
        # All IDs are model-local; the installed DBMS resource ID is retained.
        data = E.tostring(self.tree.getroot(), xml_declaration=True, encoding="UTF-8", pretty_print=True)
        oid = self.model.findtext("a:ObjectID", namespaces=NS)
        pi = f'<?PowerDesigner AppLocale="UTF16" ID="{{{oid}}}" Label="" Name="Online Shopping" Objects="{self.n}" Symbols="0" Target="MySQL 5.0" Type="{{CDE44E21-9669-11D1-9914-006097355D9B}}" signature="PDM_DATA_MODEL_XML" version="16.7.1.6488"?>\n'.encode()
        decl, body = data.split(b"\n", 1)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(decl + b"\n" + pi + body)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    seed = WORK / "base.pdm"
    if not seed.exists():
        if len(sys.argv) != 2:
            raise SystemExit("First run: build_models.py PATH_TO_EXISTING_MYSQL_POWERDESIGNER_PDM")
        original = E.parse(sys.argv[1])
        d = original.find(".//o:PhysicalDiagram", NS)
        (WORK / "pdm-display.txt").write_text(d.findtext("a:DisplayPreferences", namespaces=NS), encoding="utf-8")
        original.write(str(seed), encoding="UTF-8", xml_declaration=True)
    schema = parse_legacy_schema()
    current = parse_schema()
    (WORK / "schema.json").write_text(json.dumps(schema, indent=2, ensure_ascii=False), encoding="utf-8")
    (WORK / "schema-3nf.json").write_text(json.dumps(current, indent=2), encoding="utf-8")
    full = {"category": (0, 0), "product": (35000, 0), "favorite": (70000, 0), "cart": (105000, 0), "notice": (0, 28000), "user": (35000, 28000), "order_item": (70000, 28000), "complaint": (105000, 28000), "address": (35000, 55000), "order": (70000, 55000), "payment": (105000, 55000)}
    commerce = {"user": (0, 0), "address": (0, 27000), "order": (35000, 27000), "payment": (35000, 54000), "product": (70000, 0), "order_item": (70000, 27000), "complaint": (105000, 27000)}
    catalog = {"category": (0, 0), "product": (35000, 0), "favorite": (70000, 0), "cart": (70000, 25000), "user": (35000, 30000), "address": (0, 30000), "notice": (35000, 57000)}
    for alternative in [False, True]:
        data = current if alternative else schema
        m = NativeModel(seed, data, alternative)
        m.build()
        m.diagram("01 All tables and keys", full)
        m.diagram("02 Orders payments and complaints", commerce)
        m.diagram("03 Users and catalog", catalog)
        path = OUT / ("normalization/OnlineShopping_3NF.pdm" if alternative else "OnlineShopping.pdm")
        m.save(path)
    print(json.dumps({"current": inventory(current), "historical": inventory(schema), "source_sha256_lf": current["sha256"]}))


if __name__ == "__main__":
    main()
