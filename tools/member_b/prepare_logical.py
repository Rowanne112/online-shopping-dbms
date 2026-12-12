"""Set explicit LDM cardinalities and add a non-generating N:N summary view."""
import copy
import re
import time
import uuid
from artifact_io import publish
from lxml import etree as E
from build_models import ROOT, NS, parse_legacy_schema


def main():
    outputs={}
    path = ROOT / 'models/member-b/OnlineShopping.ldm'
    tree = E.parse(str(path))
    model = tree.find('.//o:Model', NS)
    ids = {e.get('Id'): e for e in tree.iter() if e.get('Id')}
    counter = max(int(k[1:]) for k in ids) + 1

    def setv(obj, name, value):
        el = obj.find('a:' + name, NS)
        if el is None: el = E.SubElement(obj, '{attribute}' + name)
        el.text = str(value)

    def obj(parent, kind, name=None):
        nonlocal counter
        el = E.SubElement(parent, '{object}' + kind, Id='o' + str(counter)); counter += 1
        setv(el, 'ObjectID', str(uuid.uuid4()).upper())
        setv(el, 'CreationDate', int(time.time())); setv(el, 'ModificationDate', int(time.time()))
        setv(el, 'Creator', 'Member B'); setv(el, 'Modifier', 'Member B')
        if name: setv(el, 'Name', name); setv(el, 'Code', name)
        return el

    def ref(parent, collection, kind, target):
        old = parent.find('c:' + collection, NS)
        if old is not None: parent.remove(old)
        coll = E.SubElement(parent, '{collection}' + collection)
        E.SubElement(coll, '{object}' + kind, Ref=target.get('Id'))

    schema = parse_legacy_schema()
    entities = {e.findtext('a:Code', namespaces=NS): e for e in model.findall('c:Entities/o:Entity', NS)}
    attrs = {(name, a.findtext('a:Code', namespaces=NS)): a for name, e in entities.items() for a in e.findall('c:Attributes/o:EntityAttribute', NS)}
    identifiers = {}
    for name, entity in entities.items():
        for ident in entity.findall('c:Identifiers/o:Identifier', NS):
            codes = tuple(ids[a.get('Ref')].findtext('a:Code', namespaces=NS) for a in ident.findall('c:Identifier.Attributes/o:EntityAttribute', NS))
            identifiers[name, codes] = ident
    relations = {e.findtext('a:Code', namespaces=NS): e for e in model.findall('c:Relationships/o:Relationship', NS)}
    for data in schema['references']:
        rel = relations[data['name']]
        ref(rel, 'Object1', 'Entity', entities[data['parent']])
        ref(rel, 'Object2', 'Entity', entities[data['child']])
        ref(rel, 'ParentIdentifier', 'Identifier', identifiers[data['parent'], tuple(data['parent_columns'])])
        one = any(set(k['columns']).issubset(data['child_columns']) for k in schema['tables'][data['child']]['keys'])
        nullable = any(not c['mandatory'] for c in schema['tables'][data['child']]['columns'] if c['name'] in data['child_columns'])
        setv(rel, 'Entity1ToEntity2RoleCardinality', '0,1' if one else '0,n')
        setv(rel, 'Entity2ToEntity1RoleCardinality', '0,1' if nullable else '1,1')
        for tag in ['DominantRole', 'DependentRole']:
            old = rel.find('a:' + tag, NS)
            if old is not None: rel.remove(old)
        if one: setv(rel, 'DominantRole', 'A')
        if set(data['child_columns']).issubset(schema['tables'][data['child']]['keys'][0]['columns']):
            setv(rel, 'DependentRole', 'B')
        joins = rel.find('c:Joins', NS)
        for child in list(joins): joins.remove(child)
        for parent_col, child_col in zip(data['parent_columns'], data['child_columns']):
            join = obj(joins, 'RelationshipJoin')
            ref(join, 'Object1', 'EntityAttribute', attrs[data['parent'], parent_col])
            ref(join, 'Object2', 'EntityAttribute', attrs[data['child'], child_col])
    options = model.find('a:ModelOptionsText', NS)
    options.text = options.text.replace('RlshAllowNN=No', 'RlshAllowNN=Yes').replace('RlshGenNN=Yes', 'RlshGenNN=No')
    setv(model, 'Comment', 'Member B LDM aligned with the integrated eleven-table SQL. Sixteen resolved relationships implement the physical FKs. The seventeenth relationship is an explicitly non-generating Order-Product N:N business summary, resolved by Order Item. Order and Complaint retain the documented implementation normalization exceptions.')
    if 'order_product_summary' not in relations:
        nn = obj(model.find('c:Relationships', NS), 'Relationship', 'order_product_summary')
        setv(nn, 'Name', 'Order-Product N:N (resolved by Order Item)')
        setv(nn, 'Generated', 0)
        setv(nn, 'Entity1ToEntity2RoleCardinality', '0,n'); setv(nn, 'Entity2ToEntity1RoleCardinality', '0,n')
        setv(nn, 'Comment', 'Conceptual summary only. Generated is false: do not create a second association table or FK. The detailed implementation uses order_item, UNIQUE(order_id,product_id), quantity and historical unit_price. SQL permits zero lines temporarily; checkout must require one or more before completion.')
        ref(nn, 'Object1', 'Entity', entities['order']); ref(nn, 'Object2', 'Entity', entities['product'])
        relations['order_product_summary'] = nn
    for el in tree.findall('.//a:Creator', NS) + tree.findall('.//a:Modifier', NS): el.text = 'Member B'
    diagrams = model.find('c:LogicalDiagrams', NS)
    old = next((d for d in diagrams if d.findtext('a:Code', namespaces=NS) == '04 Cardinality examples'), None)
    if old is not None: diagrams.remove(old)
    d = obj(diagrams, 'LogicalDiagram', '04 Cardinality examples')
    prefs = diagrams[0].findtext('a:DisplayPreferences', namespaces=NS)
    prefs = re.sub(r'(?:Arial|新宋体|宋体),8,', 'Times New Roman,10,', prefs)
    prefs = prefs.replace('Entity.Identifiers=Yes', 'Entity.Identifiers=No')
    prefs = prefs.replace('Relationship.Entity2ToEntity1RoleCardinality=No', 'Relationship.Entity2ToEntity1RoleCardinality=Yes').replace('Relationship.Entity1ToEntity2RoleCardinality=No', 'Relationship.Entity1ToEntity2RoleCardinality=Yes')
    prefs = prefs.replace('Relationship.DisplayName=No', 'Relationship.DisplayName=Yes')
    setv(d, 'DisplayPreferences', prefs)
    symbols = E.SubElement(d, '{collection}Symbols')
    positions = {'user': (0,0), 'address': (35000,0), 'order': (0,26000), 'payment': (35000,26000), 'order_item': (0,52000), 'product': (35000,52000)}
    nodes = {}
    source_symbols = {ids[s.find('c:Object',NS)[0].get('Ref')].findtext('a:Code',namespaces=NS):s for s in diagrams[0].findall('c:Symbols/o:EntitySymbol',NS)}
    for name,(x,y) in positions.items():
        source=source_symbols[name]; node=obj(symbols,'EntitySymbol')
        for a in source:
            if E.QName(a).namespace=='attribute' and E.QName(a).localname not in {'ObjectID','CreationDate','ModificationDate','Creator','Modifier','Rect','History'}: node.append(copy.deepcopy(a))
        setv(node,'Rect',f'(({x},{y}), ({x+25000},{y+17000}))')
        ref(node,'Object','Entity',entities[name]);nodes[name]=node
    names=['fk_address_user','fk_order_buyer','fk_payment_order','fk_order_item_order','fk_order_item_product','order_product_summary']
    for name in names:
        relation=relations[name]
        a=next(k for k,v in entities.items() if v.get('Id')==relation.find('c:Object1',NS)[0].get('Ref'))
        b=next(k for k,v in entities.items() if v.get('Id')==relation.find('c:Object2',NS)[0].get('Ref'))
        link=obj(symbols,'RelationshipSymbol')
        ref(link,'SourceSymbol','EntitySymbol',nodes[a]);ref(link,'DestinationSymbol','EntitySymbol',nodes[b]);ref(link,'Object','Relationship',relation)
        setv(link,'LineColor',6579300);setv(link,'FontList','CENTER 0 Times New Roman,10,N\nSOURCE 0 Times New Roman,10,N\nDESTINATION 0 Times New Roman,10,N')
        setv(link,'CornerStyle',2)
    # Physical detail views carry explicit cardinalities as well.
    for model_path in [ROOT/'models/member-b/OnlineShopping.pdm',ROOT/'models/member-b/normalization/OnlineShopping_3NF.pdm']:
        pt=E.parse(str(model_path))
        for el in pt.findall('.//a:DisplayPreferences',NS):
            el.text=el.text.replace('Reference.Cardinality=No','Reference.Cardinality=Yes')
        outputs[model_path]=E.tostring(pt,encoding='UTF-8',xml_declaration=True,pretty_print=True)
    for el in tree.findall('.//a:DisplayPreferences',NS):
        el.text=re.sub(r'(?:Arial|新宋体|宋体),8,','Times New Roman,10,',el.text)
        el.text=el.text.replace('Relationship.Entity2ToEntity1RoleCardinality=No','Relationship.Entity2ToEntity1RoleCardinality=Yes').replace('Relationship.Entity1ToEntity2RoleCardinality=No','Relationship.Entity1ToEntity2RoleCardinality=Yes')
        el.text=el.text.replace('Entity.Identifiers=Yes','Entity.Identifiers=No')
    for el in tree.findall('.//a:FontList',NS): el.text=re.sub(r'(?:Arial|新宋体|宋体),8,','Times New Roman,10,',el.text)
    outputs[path]=E.tostring(tree,encoding='UTF-8',xml_declaration=True,pretty_print=True)
    publish(outputs)
    print('Prepared 11-entity LDM, 16 resolved links, 1 non-generating N:N summary and four diagrams.')


if __name__=='__main__':main()
