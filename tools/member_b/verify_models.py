"""Verify model semantics against SQL; add export margins or trim whitespace."""
import argparse
import json
import re
import subprocess
import sys
import uuid
from io import BytesIO
sys.dont_write_bytecode = True
from lxml import etree as E
from build_models import ROOT, NS, parse_schema, parse_legacy_schema
from schema_contract import validate_schema
from sql_utils import canonical_sql
from artifact_io import publish, sha256_lf

if not __debug__:
    raise RuntimeError('Run the model verifier without Python -O; assertions must be enabled.')

MODEL_FILES=('OnlineShopping.pdm','OnlineShopping.ldm','normalization/OnlineShopping_3NF.pdm','normalization/OnlineShopping_3NF.ldm')
DIAGRAMS={'ldm':4,'pdm':3,'3nf-ldm':4,'3nf-pdm':3}


def save_xml(tree,path):
    publish({path:E.tostring(tree,encoding='UTF-8',xml_declaration=True,pretty_print=True)})


def value(el, name, default=''):
    return el.findtext('a:' + name, default=default, namespaces=NS)


def load(path):
    tree=E.parse(str(path))
    ids={e.get('Id'):e for e in tree.iter() if e.get('Id')}
    assert len(ids)==len([e for e in tree.iter() if e.get('Id')]), f'Duplicate IDs in {path}'
    for e in tree.iter():
        if e.get('Ref'): assert e.get('Ref') in ids, f'Dangling ref {e.get("Ref")} in {path}'
    return tree,ids


def keyed(elements, label):
    result={}
    for element in elements:
        name=value(element,'Code')
        if not name or name in result:
            raise ValueError('Missing or duplicate native '+label+' code: '+name)
        result[name]=element
    return result


def obj(el,collection,ids):
    c=el.find('c:'+collection,NS)
    return ids[c[0].get('Ref')]


def field_list(el,collection,ids,tag='Column'):
    return [value(ids[c.get('Ref')],'Code') for c in el.findall('c:'+collection+'/o:'+tag,NS)]


canon = canonical_sql


def audit_pdm(path,schema):
    validate_schema(schema)
    tree,ids=load(path);model=tree.find('.//o:Model',NS)
    tables=keyed(model.findall('c:Tables/o:Table',NS),'table')
    assert set(tables)==set(schema['tables'])
    for name,source in schema['tables'].items():
        t=tables[name]
        columns=keyed(t.findall('c:Columns/o:Column',NS),'column')
        assert list(columns)==[c['name'] for c in source['columns']], ('Columns',name)
        for c in source['columns']:
            native=columns[c['name']]
            assert canon(value(native,'DataType'))==canon(c['type']), ('Type',name,c['name'],value(native,'DataType'),c['type'])
            assert (value(native,'Column.Mandatory','0')=='1')==c['mandatory'], ('Null',name,c['name'])
            assert (value(native,'Identity','0')=='1')==c['identity'], ('Identity',name,c['name'])
            assert canon(value(native,'DefaultValue'))==canon(c['default'] or ''), ('Default',name,c['name'])
        keys={name:field_list(k,'Key.Columns',ids) for name,k in keyed(t.findall('c:Keys/o:Key',NS),'key').items()}
        assert keys=={k['name']:k['columns'] for k in source['keys']}, ('Keys',name,keys)
        pk=obj(t,'PrimaryKey',ids)
        assert field_list(pk,'Key.Columns',ids)==source['keys'][0]['columns'], ('PK',name)
        if source['checks']:
            expected=' AND '.join('('+c['expression']+')' for c in source['checks'])
            assert canon(value(t,'ServerCheckExpression'))==canon(expected), ('CHECK',name)
            for c in source['checks']:assert c['name'] in value(t,'Comment')
        else:
            assert not value(t,'ServerCheckExpression').strip(), ('Unexpected CHECK',name)
    references=keyed(model.findall('c:References/o:Reference',NS),'reference')
    assert set(references)=={r['name'] for r in schema['references']}
    for source in schema['references']:
        r=references[source['name']]
        assert value(obj(r,'ParentTable',ids),'Code')==source['parent']
        assert value(obj(r,'ChildTable',ids),'Code')==source['child']
        joins=r.findall('c:Joins/o:ReferenceJoin',NS)
        assert [(value(obj(j,'Object1',ids),'Code'),value(obj(j,'Object2',ids),'Code')) for j in joins]==list(zip(source['parent_columns'],source['child_columns'])), ('FK joins',source['name'])
        assert value(r,'DeleteConstraint')==('2' if source['delete']=='CASCADE' else '1')
        assert value(r,'UpdateConstraint')=='1'
        unique=any(set(k['columns']).issubset(source['child_columns']) for k in schema['tables'][source['child']]['keys'])
        assert value(r,'Cardinality')==('0..1' if unique else '0..*')
    indexes={}
    for name,t in tables.items():
        for ix in t.findall('c:Indexes/o:Index',NS):
            if value(ix,'Code').startswith('idx_'):
                indexes[value(ix,'Code')]=(name,[value(obj(c,'Column',ids),'Code') for c in ix.findall('c:IndexColumns/o:IndexColumn',NS)])
    assert indexes=={i['name']:(i['table'],i['columns']) for i in schema['indexes']}, ('Indexes',indexes)
    views={name:value(v,'View.SQLQuery') for name,v in keyed(model.findall('c:Views/o:View',NS),'view').items()}
    assert set(views)=={v['name'] for v in schema['views']}
    for v in schema['views']:assert canon(views[v['name']])==canon(v['query']), ('View',v['name'])
    triggers={}
    for name,table in tables.items():
        for trigger_name,t in keyed(table.findall('c:Triggers/o:Trigger',NS),'trigger').items():
            if trigger_name in triggers:raise ValueError('Duplicate native trigger: '+trigger_name)
            triggers[trigger_name]=(name,t)
    assert set(triggers)=={t['name'] for t in schema.get('triggers',[])},('Triggers',set(triggers))
    for expected in schema.get('triggers',[]):
        name,t=triggers[expected['name']]
        assert name==expected['table']
        assert value(t,'Time').lower()==expected['time'].lower() and value(t,'Event').lower()==expected['event'].lower()
        assert canon(value(t,'Text').rstrip(';'))==canon(expected['sql'].rstrip(';')),('Trigger definition',expected['name'])
    return {'file':str(path.relative_to(ROOT)).replace('\\','/'),'tables':len(tables),'columns':sum(len(t['columns']) for t in schema['tables'].values()),'foreign_keys':len(references),'unique_keys':sum(len(t['keys'])-1 for t in schema['tables'].values()),'check_expressions':sum(len(t['checks']) for t in schema['tables'].values()),'explicit_indexes':len(indexes),'views':len(views),'triggers':len(triggers),'result':'PASS'}


def audit_ldm(schema,native,relative='OnlineShopping.ldm'):
    validate_schema(schema)
    path=ROOT/'models/member-b'/relative;tree,ids=load(path);m=tree.find('.//o:Model',NS)
    entities=keyed(m.findall('c:Entities/o:Entity',NS),'entity')
    assert set(entities)==set(schema['tables'])
    attr_owners={}
    for name,entity in entities.items():
        attrs=entity.findall('c:Attributes/o:EntityAttribute',NS)
        assert [value(a,'Code') for a in attrs]==[c['name'] for c in schema['tables'][name]['columns']],('LDM attributes',name)
        for a in attrs:attr_owners[a.get('Id')]=(name,value(a,'Code'))
        pk=obj(entity,'PrimaryIdentifier',ids)
        assert field_list(pk,'Identifier.Attributes',ids,'EntityAttribute')==schema['tables'][name]['keys'][0]['columns']
        for a,source in zip(attrs,schema['tables'][name]['columns']):
            assert (value(a,'LogicalAttribute.Mandatory','0')=='1')==source['mandatory'],('LDM nullability',name,source['name'])
    rels=keyed(m.findall('c:Relationships/o:Relationship',NS),'relationship')
    assert set(rels)=={r['name'] for r in schema['references']}|{'order_product_summary'}
    for data in schema['references']:
        rel=rels[data['name']]
        actual=[]
        for join in rel.findall('c:Joins/o:RelationshipJoin',NS):
            actual.append(frozenset([attr_owners[obj(join,'Object1',ids).get('Id')],attr_owners[obj(join,'Object2',ids).get('Id')]]))
        expected=[frozenset([(data['parent'],p),(data['child'],c)]) for p,c in zip(data['parent_columns'],data['child_columns'])]
        assert actual==expected, ('LDM joins',data['name'],actual,expected)
    checked={r['code']:r for model in native['models'] if model['file']==relative for r in model['cardinalities']}
    recorded=[r for model in native['models'] if model['file']==relative for r in model['cardinalities']]
    assert len(recorded)==len(checked) and set(checked)==set(rels), 'Duplicate or incomplete native cardinality evidence'
    for data in schema['references']:
        r=checked[data['name']]
        assert r['parent']==data['parent'] and r['child']==data['child'],('Native LDM direction',data['name'])
        unique=any(set(k['columns']).issubset(data['child_columns']) for k in schema['tables'][data['child']]['keys'])
        nullable=any(not c['mandatory'] for c in schema['tables'][data['child']]['columns'] if c['name'] in data['child_columns'])
        children='0,1' if unique else '0,n';owner='0,1' if nullable else '1,1'
        expected=(children,owner) if r['object1']==data['parent'] else (owner,children)
        assert (r['forward'],r['backward'])==expected, ('Native cardinality',data['name'])
    assert checked['order_product_summary']['generated'] is False
    assert checked['order_product_summary']['forward']==checked['order_product_summary']['backward']=='0,n'
    return {'entities':len(entities),'attributes':len(attr_owners),'resolved_relationships':len(schema['references']),'non_generating_many_to_many_summary':1,'diagrams':4,'all_native_parent_child_and_min_max_checks':'PASS','result':'PASS'}


def selected_ldm():
    path=ROOT/'models/member-b/OnlineShopping.ldm';tree,ids=load(path);m=tree.find('.//o:Model',NS)
    schema=parse_schema()
    (ROOT/'.local/member-b/schema-3nf.json').write_text(json.dumps(schema,indent=2),encoding='utf-8')
    def setv(el,name,text):
        ch=el.find('a:'+name,NS)
        if ch is None:ch=E.SubElement(el,'{attribute}'+name)
        ch.text=str(text)
    for el in tree.findall('.//a:ObjectID',NS):el.text=str(uuid.uuid4()).upper()
    setv(m,'Name','Online Shopping - Selected 3NF Logical Data Model')
    setv(m,'Code','online_shopping_3nf_ldm')
    setv(m,'Comment','Selected 3NF design under the documented ownership dependencies. Removes Order.buyer_id and Complaint.order_id/complainant_id. Member C PR #5 integrated this contract. Address strings use byte-exact comparisons and all values/owners are immutable on UPDATE.')
    entities={value(e,'Code'):e for e in m.findall('c:Entities/o:Entity',NS)}
    attrs={};keys={}
    for name,entity in entities.items():
        ac=entity.find('c:Attributes',NS);allowed={c['name'] for c in schema['tables'][name]['columns']}
        setv(entity,'Comment',schema['tables'][name]['comment'])
        for a in list(ac):
            if value(a,'Code') not in allowed:ac.remove(a)
            else:attrs[name,value(a,'Code')]=a
        kc=entity.find('c:Identifiers',NS);allowed_keys={k['name'] for k in schema['tables'][name]['keys']}
        for k in list(kc):
            if value(k,'Code') not in allowed_keys:kc.remove(k)
        for k in schema['tables'][name]['keys']:
            keys[name,tuple(k['columns'])]=next(e for e in kc if value(e,'Code')==k['name'])
    rc=m.find('c:Relationships',NS)
    for rel in list(rc):
        if value(rel,'Code') in {'fk_order_buyer','fk_complaint_buyer'}:rc.remove(rel)
        elif value(rel,'Code')=='fk_order_address_owner':setv(rel,'Code','fk_order_address');setv(rel,'Name','uses shipping address')
        elif value(rel,'Code')=='fk_complaint_line':setv(rel,'Code','fk_complaint_order_item');setv(rel,'Name','concerns order line')
    rels={value(e,'Code'):e for e in rc}
    n=max(int(i[1:]) for i in ids)+1
    for data in schema['references']:
        rel=rels[data['name']]
        pi=rel.find('c:ParentIdentifier',NS);pi[0].set('Ref',keys[data['parent'],tuple(data['parent_columns'])].get('Id'))
        joins=rel.find('c:Joins',NS)
        for j in list(joins):joins.remove(j)
        for pc,cc in zip(data['parent_columns'],data['child_columns']):
            j=E.SubElement(joins,'{object}RelationshipJoin',Id='o'+str(n));n+=1
            for tag,key in [('Object1',(data['parent'],pc)),('Object2',(data['child'],cc))]:
                c=E.SubElement(j,'{collection}'+tag);E.SubElement(c,'{object}EntityAttribute',Ref=attrs[key].get('Id'))
    # Remove references to removed relations/attributes/identifiers.
    remaining={e.get('Id') for e in tree.iter() if e.get('Id')}
    for symbols in tree.findall('.//c:Symbols',NS):
        for s in list(symbols):
            o=s.find('c:Object',NS)
            if o is not None and o[0].get('Ref') not in remaining:symbols.remove(s)
    for e in list(tree.iter()):
        if e.get('Ref') and e.get('Ref') not in remaining:e.getparent().remove(e)
    # The 04 view replaces direct buyer ownership with Order -> Address (N:1).
    d=next(d for d in tree.findall('.//o:LogicalDiagram[@Id]',NS) if value(d,'Code').startswith('04'))
    syms=d.find('c:Symbols',NS)
    nodes={value(obj(s,'Object',ids),'Code'):s for s in syms.findall('o:EntitySymbol',NS)}
    link=E.SubElement(syms,'{object}RelationshipSymbol',Id='o'+str(n));n+=1
    # Copy native orientation from the existing address/order link in a detail view.
    source_link=next(s for s in tree.findall('.//o:RelationshipSymbol[@Id]',NS) if s is not link and s.find('c:Object',NS) is not None and s.find('c:Object',NS)[0].get('Ref')==rels['fk_order_address'].get('Id'))
    for a in source_link:
        if E.QName(a).namespace=='attribute':link.append(E.fromstring(E.tostring(a)))
    for tag,name in [('SourceSymbol','order'),('DestinationSymbol','address')]:
        c=E.SubElement(link,'{collection}'+tag);E.SubElement(c,'{object}EntitySymbol',Ref=nodes[name].get('Id'))
    c=E.SubElement(link,'{collection}Object');E.SubElement(c,'{object}Relationship',Ref=rels['fk_order_address'].get('Id'))
    points=[(7000,26000),(7000,36000),(46500,36000),(46500,44000)]
    setv(link,'ListOfPoints','('+','.join(f'({x},{y})' for x,y in points)+')')
    setv(link,'Rect','((7000,26000), (46500,44000))')
    target=ROOT/'models/member-b/normalization/OnlineShopping_3NF.ldm'
    # Regenerate the processing-instruction model ID to distinguish the copy.
    data=E.tostring(tree.getroot(),encoding='UTF-8',xml_declaration=True,pretty_print=True)
    decl,body=data.split(b'\n',1)
    pi=('<?PowerDesigner AppLocale="UTF16" ID="{'+value(m,'ObjectID')+'}" Name="Online Shopping Selected 3NF Logical Model" Type="{5F45F978-C4F3-4E35-A3FC-AF3318663A0F}" signature="LDM_DATA_MODEL_XML" version="16.7.1.6488"?>\n').encode()
    target.write_bytes(decl+b'\n'+pi+body)
    print('Created selected 3NF logical model: 11 entities, 64 attributes, 14 resolved relationships and one N:N summary.')


def pad():
    paths=[ROOT/'models/member-b'/name for name in MODEL_FILES]
    outputs={}
    for path in paths:
        tree,ids=load(path);n=max(int(k[1:]) for k in ids)+1
        for symbols in tree.findall('.//c:Symbols',NS):
            for el in list(symbols):
                if E.QName(el).localname=='RectangleSymbol':symbols.remove(el)
            points=[]
            for el in symbols:
                r=value(el,'Rect')
                if r:
                    numbers=list(map(int,re.findall(r'-?\d+',r)))
                    if len(numbers)!=4:raise ValueError('Malformed native symbol rectangle: '+str(path))
                    points.extend([(numbers[0],numbers[1]),(numbers[2],numbers[3])])
            if not points:raise ValueError('Cannot pad an empty native diagram: '+str(path))
            xs,ys=zip(*points)
            el=E.Element('{object}RectangleSymbol',Id='o'+str(n));n+=1
            data={'Text':'','Rect':f'(({min(xs)-12000},{min(ys)-12000}), ({max(xs)+24000},{max(ys)+12000}))','AutoAdjustToText':'0','LineColor':'16777215','FillColor':'16777215','BrushStyle':'0','ManuallyResized':'1'}
            for k,v in data.items():E.SubElement(el,'{attribute}'+k).text=v
            symbols.insert(0,el)
        outputs[path]=E.tostring(tree,encoding='UTF-8',xml_declaration=True,pretty_print=True)
    publish(outputs)
    print('Added native white export frames to all model diagrams.')


def repair():
    # PowerDesigner can migrate a default-named attribute when a relationship's
    # ends change. Bind the resolved joins to the team's existing FK attributes.
    path=ROOT/'models/member-b/OnlineShopping.ldm';tree,ids=load(path)
    schema=parse_legacy_schema();model=tree.find('.//o:Model',NS)
    n=max(int(k[1:]) for k in ids)+1
    entities={value(e,'Code'):e for e in model.findall('c:Entities/o:Entity',NS)}
    attrs={};keys={}
    def collection(parent,name):
        old=parent.find('c:'+name,NS)
        if old is not None:parent.remove(old)
        return E.SubElement(parent,'{collection}'+name)
    def reference(parent,name,kind,target):
        c=collection(parent,name);E.SubElement(c,'{object}'+kind,Ref=target.get('Id'))
    for name,entity in entities.items():
        ac=entity.find('c:Attributes',NS)
        found={value(a,'Code'):a for a in ac}
        for a in list(ac):ac.remove(a)
        for c in schema['tables'][name]['columns']:
            a=found[c['name']];ac.append(a);attrs[name,c['name']]=a
        kc=entity.find('c:Identifiers',NS)
        native_keys={value(k,'Code'):k for k in kc}
        for data in schema['tables'][name]['keys']:
            key=native_keys[data['name']]
            keys[name,tuple(data['columns'])]=key
            c=collection(key,'Identifier.Attributes')
            for code in data['columns']:E.SubElement(c,'{object}EntityAttribute',Ref=attrs[name,code].get('Id'))
            if data['primary']:reference(entity,'PrimaryIdentifier','Identifier',key)
    rels={value(r,'Code'):r for r in model.findall('c:Relationships/o:Relationship',NS)}
    for data in schema['references']:
        rel=rels[data['name']]
        reference(rel,'ParentIdentifier','Identifier',keys[data['parent'],tuple(data['parent_columns'])])
        joins=collection(rel,'Joins')
        for pc,cc in zip(data['parent_columns'],data['child_columns']):
            join=E.SubElement(joins,'{object}RelationshipJoin',Id='o'+str(n));n+=1
            reference(join,'Object1','EntityAttribute',attrs[data['parent'],pc])
            reference(join,'Object2','EntityAttribute',attrs[data['child'],cc])
    # Generation links are optional; remove them rather than retain external
    # references to earlier PDM generations or deleted automatic aliases.
    for tag in ['GenerationOrigins','TargetModels']:
        old=model.find('c:'+tag,NS)
        if old is not None:model.remove(old)
    remaining={e.get('Id') for e in tree.iter() if e.get('Id')}
    for e in list(tree.iter()):
        if e.get('Ref') and e.get('Ref') not in remaining:e.getparent().remove(e)
    save_xml(tree,path)
    print('Bound all 16 LDM relationships to the original 67 SQL attributes and exact parent identifiers.')


def relink():
    path=ROOT/'models/member-b/OnlineShopping.ldm';tree,ids=load(path)
    positions={'user':(0,0),'address':(30000,0),'order':(0,18000),'payment':(30000,18000),'order_item':(0,36000),'product':(30000,36000)}
    for d in tree.findall('.//o:LogicalDiagram[@Id]',NS):
        symbols=d.find('c:Symbols',NS)
        for s in list(symbols):
            if E.QName(s).localname in {'RelationshipSymbol','RectangleSymbol'}:symbols.remove(s)
            elif value(d,'Code').startswith('04') and E.QName(s).localname=='EntitySymbol':
                name=value(obj(s,'Object',ids),'Code');x,y=positions[name]
                s.find('a:Rect',NS).text=f'(({x},{y}), ({x+9000},{y+4000}))'
    save_xml(tree,path)
    print('Prepared native relationship-symbol reconstruction and a spacious cardinality view.')


def beautify():
    path=ROOT/'models/member-b/OnlineShopping.ldm';tree,ids=load(path)
    positions={'user':(0,44000),'address':(42000,44000),'order':(0,22000),'payment':(42000,22000),'order_item':(0,0),'product':(42000,0)}
    examples={'fk_address_user','fk_order_buyer','fk_payment_order','fk_order_item_order','fk_order_item_product','order_product_summary'}
    def setv(el,name,text):
        ch=el.find('a:'+name,NS)
        if ch is None:ch=E.SubElement(el,'{attribute}'+name)
        ch.text=str(text)
    for d in tree.findall('.//o:LogicalDiagram[@Id]',NS):
        example=value(d,'Code').startswith('04')
        pref=d.find('a:DisplayPreferences',NS)
        for key in ['Relationship.Entity1ToEntity2RoleCardinality','Relationship.Entity2ToEntity1RoleCardinality']:
            pref.text=re.sub(re.escape(key)+r'=(Yes|No)',key+'='+('Yes' if example else 'No'),pref.text)
        symbols=d.find('c:Symbols',NS)
        if example:
            for node in symbols.findall('o:EntitySymbol',NS):
                x,y=positions[value(obj(node,'Object',ids),'Code')]
                setv(node,'Rect',f'(({x},{y}), ({x+9000},{y+4000}))')
        for link in list(symbols.findall('o:RelationshipSymbol',NS)):
            code=value(obj(link,'Object',ids),'Code')
            if example and code not in examples:symbols.remove(link);continue
            setv(link,'LineColor',6579300)
            setv(link,'FontList','CENTER 0 Times New Roman,10,N\nSOURCE 0 Times New Roman,10,N\nDESTINATION 0 Times New Roman,10,N')
            if example:
                a=value(obj(obj(link,'SourceSymbol',ids),'Object',ids),'Code');b=value(obj(obj(link,'DestinationSymbol',ids),'Object',ids),'Code')
                ax,ay=positions[a];bx,by=positions[b]
                if code=='order_product_summary':
                    points=[(46500,4000),(46500,16000),(7000,16000),(7000,22000)]
                    if a=='order':points.reverse()
                elif ax==bx:
                    points=[(ax+4500,ay if by<ay else ay+4000),(bx+4500,by+4000 if by<ay else by)]
                else:
                    points=[(ax+9000 if bx>ax else ax,ay+2000),(bx if bx>ax else bx+9000,by+2000)]
                setv(link,'ListOfPoints','('+','.join(f'({x},{y})' for x,y in points)+')')
                xs,ys=zip(*points);setv(link,'Rect',f'(({min(xs)},{min(ys)}), ({max(xs)},{max(ys)}))')
    save_xml(tree,path)
    print('Styled native links and arranged the six relationship examples without label collisions.')


def trim():
    from PIL import Image, ImageChops, ImageOps
    outputs={}
    for path in [ROOT/f'docs/member-b/diagrams/{prefix}-{number:02}.png' for prefix,count in DIAGRAMS.items() for number in range(1,count+1)]:
        with Image.open(path) as source:im=source.convert('RGB')
        bbox=ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox()
        if not bbox:raise ValueError('Blank diagram export: '+str(path))
        cropped=ImageOps.expand(im.crop(bbox),border=24,fill='white')
        buffer=BytesIO();cropped.save(buffer,format='PNG');outputs[path]=buffer.getvalue()
        print(path.name,cropped.size)
    publish(outputs)


def base_revision():
    """Git provenance is optional in a complete source ZIP; SQL hashes are not."""
    try:
        result=subprocess.run(['git','rev-parse','origin/main'],cwd=ROOT,text=True,capture_output=True)
    except OSError:
        return None
    return result.stdout.strip() if result.returncode==0 else None


def audit(write_evidence=False, *, quiet=False):
    schema=parse_schema()
    historical=parse_legacy_schema()
    native=json.loads((ROOT/'docs/member-b/evidence/native-model-check.json').read_text(encoding='utf-8-sig'))
    expected_models=set(MODEL_FILES)
    assert len(native['models'])==len(expected_models) and {entry['file'] for entry in native['models']}==expected_models, 'Unexpected native model inventory'
    for entry in native['models']:
        path=ROOT/'models/member-b'/entry['file']
        assert entry.get('native_open') is True, ('Native reopening not confirmed',entry['file'])
        assert entry.get('diagrams')==(4 if path.suffix=='.ldm' else 3), ('Native diagram inventory',entry['file'])
        actual=sha256_lf(path)
        assert entry.get('sha256_lf')==actual,('Native evidence is stale; reopen and validate the model',entry['file'])
    result={'source':schema['source'],'source_sha256':schema['sha256'],'base_commit':base_revision(),'powerdesigner':native['powerdesigner_version'],'historical_source':historical['source'],'historical_sha256_lf':historical['sha256'],'historical_reference_pdm':audit_pdm(ROOT/'models/member-b/OnlineShopping.pdm',historical),'historical_reference_ldm':audit_ldm(historical,native),'selected_3nf_pdm':audit_pdm(ROOT/'models/member-b/normalization/OnlineShopping_3NF.pdm',schema),'selected_3nf_ldm':audit_ldm(schema,native,'normalization/OnlineShopping_3NF.ldm'),'result':'PASS'}
    out=ROOT/'docs/member-b/evidence/model-audit.json'
    if write_evidence:publish({out:json.dumps(result,indent=2)+'\n'})
    if not quiet:print(json.dumps(result,indent=2))
    return result


if __name__=='__main__':
    if not __debug__:raise SystemExit('Run the model verifier without Python -O; assertions must be enabled.')
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['audit','pad','trim','repair','relink','beautify','selected_ldm'])
    parser.add_argument('--write-evidence',action='store_true',help='Write model-audit.json; audit is read-only by default.')
    args=parser.parse_args()
    if args.action=='audit':audit(args.write_evidence)
    else:
        if args.write_evidence:parser.error('--write-evidence is valid only for audit')
        globals()[args.action]()
