"""Apply the researched rules and selected-design identity to B's 3NF pair."""
import json
import time
import uuid
from lxml import etree as E
from build_models import ROOT, NS, parse_schema
from model_rules import ADDRESS_IMMUTABILITY_COMMENT
from artifact_io import publish


def set_value(el, name, text):
    child=el.find('a:'+name,NS)
    if child is None:child=E.SubElement(el,'{attribute}'+name)
    child.text=str(text)


def main():
    outputs={}
    schema=parse_schema()
    work=ROOT/'.local/member-b';work.mkdir(parents=True,exist_ok=True)
    outputs[work/'schema-3nf.json']=json.dumps(schema,indent=2)
    path=ROOT/'models/member-b/normalization/OnlineShopping_3NF.pdm'
    tree=E.parse(str(path))
    model=tree.find('.//o:Model',NS)
    set_value(model,'Name','Online Shopping - Selected 3NF Physical Data Model')
    set_value(model,'Code','online_shopping_3nf')
    set_value(model,'Comment','Selected Member B 3NF design: 11 tables, 64 columns, 14 foreign keys. Member C PR #5 integrated the contract into the shared SQL. Address strings use byte-exact comparisons. The 67-column pair is a historical reference; this authoring step does not migrate an existing database.')
    address=next(t for t in model.findall('c:Tables/o:Table',NS) if t.findtext('a:Code',namespaces=NS)=='address')
    for index in address.findall('c:Indexes/o:Index',NS):
        if index.findtext('a:Code',namespaces=NS)=='idx_address_user':
            address.find('c:Indexes',NS).remove(index)
    indexes=address.find('c:Indexes',NS)
    if indexes is not None and len(indexes)==0:address.remove(indexes)
    set_value(address,'Comment',schema['tables']['address']['comment']+'\n'+ADDRESS_IMMUTABILITY_COMMENT)
    collection=address.find('c:Triggers',NS)
    if collection is None:collection=E.SubElement(address,'{collection}Triggers')
    trigger=next((t for t in collection if t.findtext('a:Code',namespaces=NS)=='trg_address_immutable'),None)
    if trigger is None:
        n=max(int(t.get('Id')[1:]) for t in tree.iter() if t.get('Id'))+1
        trigger=E.SubElement(collection,'{object}Trigger',Id='o'+str(n))
        set_value(trigger,'ObjectID',str(uuid.uuid4()).upper())
        set_value(trigger,'CreationDate',int(time.time()))
        set_value(trigger,'Creator','Member B')
    spec=schema['triggers'][0]
    for name,text in {'Name':spec['name'],'Code':spec['name'],'Time':spec['time'],'Event':spec['event'],
                      'Text':spec['sql'],'Comment':ADDRESS_IMMUTABILITY_COMMENT,
                      'Modifier':'Member B','ModificationDate':int(time.time())}.items():set_value(trigger,name,text)
    outputs[path]=E.tostring(tree,encoding='UTF-8',xml_declaration=True,pretty_print=True)
    path=path.with_suffix('.ldm');tree=E.parse(str(path))
    model=tree.find('.//o:Model',NS)
    set_value(model,'Name','Online Shopping - Selected 3NF Logical Data Model')
    set_value(model,'Code','online_shopping_3nf_ldm')
    set_value(model,'Comment','Selected Member B 3NF design under the documented buyer-owned-address dependencies. All address values and owners are immutable on UPDATE. Member C PR #5 integrated the contract; byte-exact string comparisons match the shared SQL.')
    address=next(t for t in tree.findall('.//o:Entity[@Id]',NS) if t.findtext('a:Code',namespaces=NS)=='address')
    set_value(address,'Comment',schema['tables']['address']['comment']+'\n'+ADDRESS_IMMUTABILITY_COMMENT)
    outputs[path]=E.tostring(tree,encoding='UTF-8',xml_declaration=True,pretty_print=True)
    # Keep the old pair clearly labelled as historical without changing its fields.
    for extension,kind in [('pdm','Physical'),('ldm','Logical')]:
        historical=ROOT/('models/member-b/OnlineShopping.'+extension)
        old=E.parse(str(historical));meta=old.find('.//o:Model',NS)
        set_value(meta,'Name','Online Shopping - Historical 67-column '+kind+' Reference')
        set_value(meta,'Comment','Historical d10b6f0 schema: 67 columns and 16 FKs. Frozen source: docs/member-b/history/2026-12-03/online_shopping.sql. The running team schema is the separate selected 64-column design.')
        outputs[historical]=E.tostring(old,encoding='UTF-8',xml_declaration=True,pretty_print=True)
    publish(outputs)
    print('Selected 3NF pair: 7 explicit workload indexes; immutable address rule and one native update trigger.')


if __name__=='__main__':main()
