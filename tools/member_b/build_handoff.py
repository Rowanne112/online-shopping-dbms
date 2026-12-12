"""Create the English Member B handoff and editable report contribution."""
import json
import hashlib
from io import BytesIO
from artifact_io import publish
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from schema_contract import ROOT, parse_schema, parse_legacy_schema

OUT=ROOT/'docs/member-b'
BASELINE=SCHEMA=VALIDATION=None
CHECK_COUNT=0


def refresh_context():
    """Load current evidence only when building, never as an import side effect."""
    global BASELINE,SCHEMA,VALIDATION,CHECK_COUNT
    baseline=parse_legacy_schema();schema=parse_schema()
    record=json.loads((OUT/'evidence/optimization/validation.json').read_text(encoding='utf-8'))
    if record.get('result')!='PASS' or record.get('source_sha256_lf')!=schema['sha256']:
        raise ValueError('Run current-schema MySQL validation before building the report')
    tests=record.get('tests',[]);count=record.get('passed')
    if type(count) is not int or count<=0 or count!=len(tests) or not all(t.get('result')=='PASS' for t in tests):
        raise ValueError('Incomplete live validation evidence')
    if record.get('owned_server_stopped') is not True:
        raise ValueError('Owned MySQL shutdown is not confirmed')
    if 'artifact_sha256' in record:
        artifacts=record['artifact_sha256']
        if set(artifacts)!={'explain-plans.json','catalog-explain-analyze.txt','normalized-address-indexes.txt'}:
            raise ValueError('Unexpected validation artifact inventory')
        for name,expected in artifacts.items():
            if hashlib.sha256((OUT/'evidence/optimization'/name).read_bytes()).hexdigest()!=expected:
                raise ValueError('Validation artifact hash mismatch: '+name)
    BASELINE,SCHEMA,VALIDATION,CHECK_COUNT=baseline,schema,record,count


PURPOSES={
 'user':'Customers and administrators with account credentials and status.',
 'category':'A product taxonomy with optional parent categories.',
 'product':'Catalog entries, seller, category, SKU, current price and available stock.',
 'address':'Immutable buyer-owned shipping destinations; edits insert a replacement row.',
 'order':'Order headers, shipping address, state and creation time; buyer derived through Address.',
 'order_item':'The Order–Product association with quantity and historical sale price.',
 'payment':'At most one simulated payment record for each order.',
 'favorite':'The User–Product association for saved products.',
 'cart':'The User–Product association for cart lines and quantities.',
 'complaint':'A buyer complaint about a particular order line and its handling state.',
 'notice':'Announcements published by an existing user; the application checks the administrator role.',
}
INDEX_REASONS={
 'idx_product_category_status_price':'Category and listing filters, followed by a price range or price ordering.',
 'idx_product_status_time':'Listed-product browsing ordered by publication time.',
 'idx_product_title':'Title equality or a left-anchored prefix search; not a leading-wildcard search.',
 'idx_order_address_time':'Order history for selected addresses; join Address to derive the buyer.',
 'idx_order_status_time':'Order reports filtered by state and time.',
 'idx_payment_status_time':'Successful/pending payment reports and payment-date filters.',
 'idx_notice_time':'Recent-announcement lists.',
}
NORMALIZATION=[
 'Member C integrated the selected 3NF contract through PR #5 on 2026-12-07. The current SQL and selected native models contain eleven tables, 64 columns, 14 FKs and seven additional UNIQUE constraints. B synchronized the byte-exact address rule on 2026-12-08. The older 67-column design is a frozen historical reference, not the running schema.',
 'In the earlier Order relation, order_id is a candidate key and address_id determines buyer_id under the buyer-owned-address rule. The dependency order_id -> address_id -> buyer_id is transitive. A composite ownership FK checks consistency but does not remove this non-key dependency. The selected Order therefore stores address_id and derives its buyer through Address.',
 'In the earlier Complaint relation, order_item_id determines order_id and the order determines its buyer, the only allowed complainant. Multiple complaints may concern one line. The selected Complaint stores order_item_id and removes order_id and complainant_id; its ownership path is Complaint -> Order Item -> Order -> Address -> User.',
 'Every retained mandatory FK path reaches exactly one parent, so joining those parent relations reconstructs the three removed values without multiplying rows. The checks preserve 137 rows and reconstruct the removed ownership values without mismatches. Omitted CURRENT_TIMESTAMP defaults are evaluated separately by each fresh import. Three redundant composite superkeys used solely by the old FKs are removed; the business UNIQUE keys on Order Item and Payment remain.',
 'Under the documented identifier/business dependencies, the remaining nine relations separate their subjects. Order Item.unit_price is a historical checkout price, not the current Product price; Payment.amount records a payment event. The order total is derived from lines. Nullable UNIQUE email and transaction_ref are not assumed to be relational candidate keys.',
 'The integrated design enforces immutable Address values and ownership with trg_address_immutable, a BEFORE UPDATE trigger. Its five string comparisons cast both values AS BINARY, so case, accent and trailing-space edits are rejected. All address edits insert a replacement row; no-op updates succeed and FKs restrict deletion of referenced rows. This protects historical buyers/shipping details without a concurrent order-existence read. Gift shipping or an independently owned delivery address requires a revised model. Request-level authorization still belongs in the application.',
]



def cardinality_rows():
    rows=[]
    for r in SCHEMA['references']:
        child=SCHEMA['tables'][r['child']]
        one=any(set(k['columns']).issubset(r['child_columns']) for k in child['keys'])
        nullable=any(not c['mandatory'] for c in child['columns'] if c['name'] in r['child_columns'])
        rows.append([r['parent']+' → '+r['child'],('0..1' if one else '0..N')+' children; '+('0..1' if nullable else '1')+' parent',r['name']])
    return rows


def notes(name,column):
    t=SCHEMA['tables'][name];c=column['name'];out=[]
    if c in t['keys'][0]['columns']:out.append('PK')
    if column['identity']:out.append('AUTO_INCREMENT')
    for k in t['keys'][1:]:
        if c in k['columns']:out.append('UQ ('+', '.join(k['columns'])+')')
    for r in SCHEMA['references']:
        if r['child']==name and c in r['child_columns']:
            pos=r['child_columns'].index(c)
            out.append('FK '+r['parent']+'.'+r['parent_columns'][pos]+(' [composite]' if len(r['child_columns'])>1 else ''))
    if column['default'] is not None:out.append('DEFAULT '+column['default'])
    if column['comment']:out.append(column['comment'])
    return '; '.join(out) or 'Scalar value'


def md_table(headers,rows):
    def esc(v):return str(v).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join('---' for _ in headers)+' |']+['| '+' | '.join(esc(x) for x in row)+' |' for row in rows])


def write_markdown(*, write=True):
    refresh_context()
    outputs={}
    OUT.mkdir(parents=True,exist_ok=True)
    dictionary=['# Selected 3NF data dictionary','',
        'This is the integrated team contract: 11 tables, 64 columns and 14 FKs. It follows [the selected review DDL](sql/normalized_schema_review.sql), parsed directly from [the current team SQL](../../sql/online_shopping.sql). The 67-column input is archived separately and is never used as the current schema. PK = primary key; UQ = UNIQUE.','']
    for n,t in SCHEMA['tables'].items():
        dictionary += ['## '+n,'',PURPOSES[n],'',md_table(['Attribute','MySQL type','NULL allowed','Keys, defaults and meaning'],[[c['name'],c['type'],'No' if c['mandatory'] else 'Yes',notes(n,c)] for c in t['columns']]),'']
        if t['checks']:dictionary += ['SQL CHECK expressions:','']+['- `'+c['name']+'`: `'+c['expression']+'`.' for c in t['checks']]+['']
    dictionary += ['## Derived ownership and history','',
        'Order does not store buyer_id; read it through Address.user_id. Complaint stores only order_item_id for its ownership path. Address rows are immutable on UPDATE: insert a replacement row to edit. The order summary view retains a derived buyer_id output. See [C integration](C-integration.md).','']
    outputs[OUT/'data-dictionary.md']='\n'.join(dictionary).rstrip()+'\n'
    relationships=['# Selected 3NF relationship contract','',
        'These cardinalities describe the integrated selected 3NF design in the current team SQL. `0..N` means zero or many; `1` means exactly one. An FK does not require a parent to already have a child.','',
        md_table(['Parent -> child','Participation','Physical constraint'],cardinality_rows()),'',
        '## Four required relationship types','',
        '- **1:1:** Order-Payment is optional on the Payment side: 0..1 payment rows per order, one order per payment, enforced by UNIQUE(payment.order_id).',
        '- **1:N:** One User owns 0..N Addresses; every Address has one User.',
        '- **N:1:** Many Orders refer to one Address; every Order has one Address. Its buyer is derived through that parent.',
        '- **N:N:** Order-Product is resolved through Order Item. UNIQUE(order_id,product_id), quantity and historical unit_price belong to the association. Cart/Favorite resolve two additional User-Product N:N associations.','',
        'The selected LDM contains 14 resolved relationships plus one non-generating Order-Product N:N summary, shown in diagram 04. The selected PDM has only the 14 resolved FKs. Do not generate a second association table from the summary.','',
        '## Workflow rules','',
        'Checkout must require lines, validate the authenticated owner of the selected address, preserve line prices and handle stock/payment state in a transaction. Complaint authorization follows its line to the buyer. The selected trigger enforces immutable Address values; FKs prevent referenced-address deletion. Category cycles, administrator-only notices and cross-table state transitions remain application rules.','']
    outputs[OUT/'relationships.md']='\n'.join(relationships)
    normal=['# Adopted normalization decision','']
    for paragraph in NORMALIZATION:normal += [paragraph,'']
    normal += ['## Selected source files','',
        '[LDM](../../models/member-b/normalization/OnlineShopping_3NF.ldm) and [PDM](../../models/member-b/normalization/OnlineShopping_3NF.pdm). The older pair in models/member-b/ records the frozen historical 67-column SQL only; it is checked against history/2026-12-03/online_shopping.sql.','',
        '## Exact integration work','',
        'See [C-integration.md](C-integration.md) for the three removed columns, four replaced/removed FKs, three removed superkeys, history index, immutable-address trigger, view, fixtures, tests and authorization boundary. C completed the SQL integration in PR #5. D/E use the integrated ownership paths; B now matches the approved byte-exact trigger.','',
        '## Research and verification','',
        'The synchronized native pair and review DDL passed model/native checks and {CHECK_COUNT} checks on an isolated MySQL 8.0.46 instance. Seven explicit workload indexes, one trigger and two views are represented. Eight plans were captured, without a production speedup claim. See [research](research.md) and [live validation](evidence/optimization/validation.json). No shared database migration or whole-application acceptance is claimed.','']
    outputs[OUT/'normalization.md']='\n'.join(normal).replace('{CHECK_COUNT}',str(CHECK_COUNT))
    report=['# Online Shopping Database Design: selected 3NF contract','',
        'Member C integrated this selected design in PR #5 on 2026-12-07; B synchronized its tools and trigger on 2026-12-08. Product is the CRUD entity. The current SQL and selected models share the same 64-column contract.','',
        '## Scope and entities','',md_table(['Entity','Primary key','Responsibility'],[[n,', '.join(t['keys'][0]['columns']),PURPOSES[n]] for n,t in SCHEMA['tables'].items()]),'',
        'The target has 11 tables, 64 columns, 14 FKs, 11 PKs, 7 additional UNIQUE constraints, 12 CHECK expressions, 7 explicit workload indexes, 2 views and 1 trigger.','',
        '## Logical design','',
        'The [selected LDM overview](diagrams/3nf-ldm-01.png), detail views and [four cardinality examples](diagrams/3nf-ldm-04.png) accompany the editable source. The selected LDM has 14 resolved links and one explicitly non-generating N:N summary.','',
        md_table(['Parent -> child','Participation','FK'],cardinality_rows()),'',
        'Order-Payment is 1:0..1, User-Address is 1:N, Order-Address is N:1 and Order-Product is N:N through Order Item. Empty headers may exist during checkout assembly; completing checkout requires at least one line.','',
        '## Physical design','',
        'The [selected PDM](diagrams/3nf-pdm-01.png) uses InnoDB, utf8mb4, short generated integer keys, composite Cart/Favorite keys, DECIMAL for money and mandatory/optional values matching the selected dictionary. The installed MySQL 5.0 PowerDesigner definition is a template label; the actual project contract is Oracle MySQL 8.0.31+. Use the review DDL and C-integrated script, not an unchecked export from the older template.','',
        '## Normalization','']
    for paragraph in NORMALIZATION:report += [paragraph,'']
    report += ['## Indexes and integrity','',md_table(['Index','Columns','Reason'],[[i['name'],', '.join(i['columns']),INDEX_REASONS[i['name']]] for i in SCHEMA['indexes']]),'',
        'Address.user_id uses its FK-supporting index; idx_address_user is not separately declared. Customer history joins Address and may require sorting across several addresses. v_order_summary retains derived buyer_id and line-derived totals. Twelve named CHECK expressions are grouped as equivalent checks on seven native PDM tables.','',
        '## Validation and team handoff','',
        'All four native files were saved/reopened in PowerDesigner 16.7.1.6488. The audit checks the 67-column pair against its frozen historical source and the selected pair directly against the current 64-column SQL, including types, nullability, defaults, identities, keys, exact joins/actions, cardinalities, CHECKs, indexes, views and trigger text. Native hashes reject stale records. PNG/EMF files are native exports; only outer PNG whitespace is trimmed.','',
        'An isolated MySQL 8.0.46 run preserved 137 source rows and passed {CHECK_COUNT} checks. Eight execution plans were captured; a ten-row Notice scan is an observed choice, not an error or a production benchmark. The identity-verified owned server used --no-monitor on Windows; cleanup stopped its own process handle and checked port closure.','',
        'The [completed integration and handoff](C-integration.md) records the C implementation; D/E implement against this selected ownership contract; A uses this report and selected figures. C integration is complete. This B synchronization changes only B-owned files; the current shared SQL is preserved. See [research and primary sources](research.md), [model audit](evidence/model-audit.json) and [live checks](evidence/optimization/validation.json).','']
    outputs[OUT/'report-section.md']='\n'.join(report).replace('{CHECK_COUNT}',str(CHECK_COUNT))
    if write:publish(outputs)
    return outputs
    # README.md, C-integration.md and research.md are maintained independently.


def font_style(style,size,bold=False):
    style.font.name='Times New Roman';style.font.size=Pt(size);style.font.bold=bold;style.font.color.rgb=RGBColor(0,0,0)
    rpr=style.element.get_or_add_rPr();fonts=rpr.find(qn('w:rFonts'))
    if fonts is None:fonts=OxmlElement('w:rFonts');rpr.insert(0,fonts)
    for a in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+a),'Times New Roman')
    for key in list(fonts.attrib):
        if key.endswith('Theme'):del fonts.attrib[key]


def word_table(doc,headers,rows,widths):
    table=doc.add_table(rows=1,cols=len(headers));table.autofit=False
    for col,width in zip(table.columns,widths):col.width=Inches(width)
    for cell,text,width in zip(table.rows[0].cells,headers,widths):cell.width=Inches(width);cell.text=text
    for row in rows:
        cells=table.add_row().cells
        for cell,text,width in zip(cells,row,widths):cell.width=Inches(width);cell.text=str(text)
    for i,row in enumerate(table.rows):
        pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        if i==0:
            pr.append(OxmlElement('w:tblHeader'))
        for cell in row.cells:
            cp=cell._tc.get_or_add_tcPr();borders=OxmlElement('w:tcBorders')
            for edge in ['top','left','bottom','right']:
                e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
            cp.append(borders)
            if i==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EEEEEE');cp.append(shade)
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
                p.paragraph_format.line_spacing=1.05
                if i==0:p.paragraph_format.keep_with_next=True
                for run in p.runs:run.font.name='Times New Roman';run.font.size=Pt(10.5);run.bold=(i==0)
    return table


def build_word(*, write=True):
    refresh_context()
    doc=Document();section=doc.sections[0]
    section.page_width=Inches(8.5);section.page_height=Inches(11)
    section.top_margin=section.bottom_margin=section.left_margin=section.right_margin=Inches(1)
    for name,size,bold in [('Normal',10.5,False),('Title',18,True),('Heading 1',14,True),('Heading 2',12,True),('Caption',10.5,False),('Header',10.5,False),('Footer',10.5,False)]:font_style(doc.styles[name],size,bold)
    for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
    normal=doc.styles['Normal'].paragraph_format;normal.line_spacing=1.1;normal.space_after=Pt(6)
    for name in ['Heading 1','Heading 2']:doc.styles[name].paragraph_format.keep_with_next=True
    footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
    doc.core_properties.title='Online Shopping Database Design'
    doc.core_properties.author='Member B';doc.core_properties.subject='Selected 3NF logical and physical data models; Member C integration checklist'
    def para(text):doc.add_paragraph(text)
    def source_link(paragraph,label,url):
        rid=paragraph.part.relate_to(url,RT.HYPERLINK,is_external=True)
        hyperlink=OxmlElement('w:hyperlink');hyperlink.set(qn('r:id'),rid)
        run=OxmlElement('w:r');pr=OxmlElement('w:rPr')
        fonts=OxmlElement('w:rFonts')
        for key in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+key),'Times New Roman')
        pr.append(fonts);size=OxmlElement('w:sz');size.set(qn('w:val'),'21');pr.append(size)
        underline=OxmlElement('w:u');underline.set(qn('w:val'),'single');pr.append(underline)
        run.append(pr);text=OxmlElement('w:t');text.text=label;run.append(text);hyperlink.append(run);paragraph._p.append(hyperlink)
    def page(title):doc.add_page_break();doc.add_heading(title,level=1)
    doc.add_heading('Online Shopping Database Design',0)
    para('Member B: selected 3NF logical and physical modeling')
    para('Current implementation: Member C PR #5 integrated the selected 3NF SQL on 2026-12-07. This 2026-12-08 update synchronizes the B byte-exact trigger, tools and report with that contract. Product is the CRUD entity; the older 67-column source is kept as history.')
    doc.add_heading('1. Scope and entity inventory',1)
    word_table(doc,['Entity','Primary key','Responsibility'],[[n,', '.join(t['keys'][0]['columns']),PURPOSES[n]] for n,t in SCHEMA['tables'].items()],[1.0,1.55,3.95])
    para('Selected on 2026-12-07: 11 tables, 64 columns, 14 FKs, 7 additional UNIQUE constraints, 12 CHECK expressions, 7 explicit workload indexes, 2 views and 1 address trigger. The selected models match the integrated shared SQL. The 67-column pair is historical only.')
    source=doc.add_paragraph('Implementation source: ');source_link(source,'Integrated team SQL','https://github.com/Rowanne112/online-shopping-dbms/blob/e4d3e7569c8595e3934dfae950358ffc94db9042/sql/online_shopping.sql')
    page('2. Relationships and participation')
    para('The table states how many children one parent may have, and how many parents one child must have. SQL permits zero order lines while a header is being assembled; checkout must require a nonempty completed order.')
    word_table(doc,['Parent → child','Minimum and maximum','Foreign key'],cardinality_rows(),[1.6,2.0,2.9])
    para('Order–Payment is 1:0..1, because a new order may have no payment and payment.order_id is UNIQUE. A payment belongs to exactly one order. The same row records one payment lifecycle; multiple attempts are outside this model.')
    para('User-Address provides 1:N; Order-Address provides N:1. Order-Product is N:N, resolved by Order Item; Cart and Favorite resolve further User-Product N:N associations.')
    page('3. Four relationship types in the LDM')
    doc.add_picture(str(OUT/'diagrams/3nf-ldm-04.png'),width=Inches(5.5))
    doc.add_paragraph('Figure 1. Native PowerDesigner relationship examples. Labels 0,n and 1,1 mean zero-to-many and exactly one. Order–Payment is optional on the Payment side.',style='Caption')
    para('The selected LDM contains 11 entities, 64 attributes and 14 resolved relationships. One additional Order-Product N:N summary has generation disabled and is already resolved by Order Item. It does not create another association table.')
    page('4. Physical model and normalization')
    para('The PDM maps identifiers to MySQL INT/AUTO_INCREMENT keys, uses composite primary keys for Cart/Favorite, and keeps exact VARCHAR, DECIMAL, DATETIME and ENUM definitions. NULL represents optional values. InnoDB and utf8mb4 are the shared storage/encoding choices.')
    for text in NORMALIZATION[:4]:para(text)
    ref=doc.add_paragraph('Normalization framework: ');source_link(ref,'Microsoft database design basics','https://support.microsoft.com/en-us/access/database-design-basics')
    para('The selected model removes Order.buyer_id and Complaint.order_id/complainant_id. The remaining subjects separate current catalog facts, historical line prices and payment events. Under the documented business dependencies, the chosen schema satisfies the 3NF design target. C completed schema integration in PR #5; D still owns the request-level shopping workflow.')
    para('The decomposition is lossless under the current mandatory FK chain and address-ownership rules: each removed reference is reconstructed through exactly one parent. The integrated SQL enforces address immutability; application authorization must follow the same ownership path.')
    para('The selected PDM and review DDL now enforce immutable address values/ownership with trg_address_immutable. Edits insert replacement rows and FKs restrict referenced-row deletion. The five string fields use null-safe byte comparisons with CAST AS BINARY. Case, accent and trailing-space changes are rejected; no-op updates succeed.')
    ref=doc.add_paragraph('Trigger mechanism: ');source_link(ref,'MySQL trigger syntax','https://dev.mysql.com/doc/refman/8.0/en/trigger-syntax.html')
    correction=doc.add_paragraph('Approved correction: ');source_link(correction,'C address-trigger correction','https://github.com/Rowanne112/online-shopping-dbms/blob/e4d3e7569c8595e3934dfae950358ffc94db9042/docs/member-c/trigger-correction.md')
    page('5. Indexes, views and integrity')
    word_table(doc,['Index','Columns','Reason'],[[i['name'],', '.join(i['columns']),INDEX_REASONS[i['name']]] for i in SCHEMA['indexes']],[2.5,1.4,2.6])
    para('Indexes follow filtering and ordering predicates; these are design rationales, not measured speedup claims. A normal title index cannot accelerate a leading-wildcard search. Avoid duplicate equivalent FK indexes when implementing the selected design.')
    ref=doc.add_paragraph('The selected design relies on the FK index for Address.user_id, retaining seven explicit workload indexes. Reference: ');source_link(ref,'MySQL foreign key indexes','https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html')
    para('v_product_browse joins catalog, category and seller. v_order_summary derives line_count and SUM(quantity × unit_price), avoiding a stored order total. Payment amount records an event and must be checked against the line-derived total by checkout.')
    para('Twelve named SQL CHECK expressions validate status domains, positive money, stock, quantities, successful-payment reference/time and complaint handling state. The native PDM stores their equivalent expressions grouped on seven tables and records all twelve original names in comments. The selected review DDL retains all twelve individual SQL constraint names.')
    para('The locally installed DBMS template is MySQL 5.0; the actual project contract is MySQL 8.0.31+. The current shared SQL implements the reviewed 3NF contract; an unchecked old-template export is not the target contract. Category acyclicity, administrator-only notice publication, stock reservation and cross-table state transitions require application logic.')
    page('6. Validation and integration handoff')
    para('PowerDesigner 16.7.1.6488 reopened and saved both delivered LDM/PDM pairs. Native saved-model verification confirms every resolved relationship’s parent, child and minimum/maximum values. PNG and EMF exports are generated by PowerDesigner; only outer white margins are trimmed from the PNGs.')
    para('The audit compares the historical pair against its frozen d10b6f0 SQL and the selected pair directly against the current 64-column SQL. It verifies exact fields, types, nullability, defaults, keys, FK joins/actions, logical participation, twelve CHECK expressions, seven explicit indexes, two views, the selected trigger and native-file hashes.')
    para('Current source: sql/online_shopping.sql. Historical source: docs/member-b/history/2026-12-03/online_shopping.sql.')
    para('Current SQL SHA-256 (LF): '+SCHEMA['sha256'])
    word_table(doc,['Recipient','Material / integration use'],[
        ['A','This English contribution, the field dictionary, relationship matrix and model exports.'],
        ['C','Schema integration is complete in PR #5. C-integration.md records the contract and remaining team handoff.'],
        ['D/E','Selected 3NF table/field names and ownership joins for ongoing implementation and query work.'],
        ['Group leader','Review the B synchronization PR, include the selected sources/figures, and coordinate the remaining application/report integration.'],
    ],[1.1,5.4])
    para('These checks verify modeling and SQL compatibility, including the unchanged E report batch. Product CRUD, web authorization/transactions and whole-application acceptance remain with their assigned owners. No existing database or earlier laboratory report is altered.')
    page('Appendix A. Attribute dictionary')
    para('PK = primary key; UQ = UNIQUE. Composite FKs must be interpreted together as listed in the relationship matrix. Types/defaults follow the selected review DDL; there are nine generated integer identifiers and two composite primary keys.')
    for name,t in SCHEMA['tables'].items():
        doc.add_heading(name,2)
        introduction=doc.add_paragraph(PURPOSES[name]);introduction.paragraph_format.keep_with_next=True
        rows=[]
        for c in t['columns']:
            typ=c['type'].replace('enum(', 'enum(\n').replace(',',',\n') if c['type'].startswith('enum') else c['type']
            rows.append([c['name'],typ,'No' if c['mandatory'] else 'Yes',notes(name,c)])
        word_table(doc,['Attribute','MySQL type','NULL','Keys, defaults and meaning'],rows,[1.25,1.5,0.65,3.1])
    page('Appendix B. Complete model overviews')
    para('These are structural overview figures. Use the accompanying native sources, PNG/EMF detail views and attribute dictionary for field-level review at a readable zoom.')
    doc.add_picture(str(OUT/'diagrams/3nf-ldm-01.png'),width=Inches(6.4))
    doc.add_paragraph('Figure 2. Selected 3NF LDM with all eleven entities. Crow’s feet show the many side; exact min/max values are retained in the native relationship properties and the matrix.',style='Caption')
    page('Appendix B. Selected 3NF PDM overview')
    doc.add_picture(str(OUT/'diagrams/3nf-pdm-01.png'),width=Inches(6.4))
    doc.add_paragraph('Figure 3. Selected 3NF PDM: 64 columns and 14 FKs. The selected schema is integrated into the current fresh-install script. Existing databases require a coordinated migration.',style='Caption')
    page('Appendix C. Research and optimization validation')
    para('Primary database documentation was reviewed on 2026-12-07. The selected physical design removes a redundant explicit address index declaration and includes an immutable-row trigger. The native model and review DDL now match the integrated C SQL, including the approved byte-exact address correction.')
    para('An owned Oracle MySQL 8.0.46 instance used the same 137-row fictional dataset across historical, current and review schemas. All eleven tables retained their row counts. {CHECK_COUNT} checks passed, including exact buyer/complaint reconstruction, trigger behavior, FK index inventory, mandatory values, CHECKs, duplicate payments and orphan references. The owned server process was stopped and port closure checked after verification.')
    para('All nine unchanged E reports also matched their published headers, rows and ordering on both the current and review schemas. Eight execution plans were captured without FORCE INDEX. Six historical-schema probes chose their intended keys; the ten-row Notice table used a scan. EXPLAIN ANALYZE executed one catalog SELECT. The evidence describes the small course fixture, not production performance or a concurrency benchmark.')
    para('The model audit now reads without writing by default and rejects stale native records using normalized model hashes. The detailed README explains opening models, dependencies, read-only checks, live validation, rebuilding, integration and troubleshooting.')
    for title,url in [
        ('SAP PowerDesigner relationship properties','https://help.sap.com/docs/SAP_POWERDESIGNER/1f914d86319d43b7b2402532666583c0/569b448601844d57afb95270c7b98c2b.html'),
        ('MySQL multiple-column indexes','https://dev.mysql.com/doc/refman/8.0/en/multiple-column-indexes.html'),
        ('MySQL clustered and secondary indexes','https://dev.mysql.com/doc/refman/8.0/en/innodb-index-types.html'),
        ('MySQL CHECK constraints','https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html'),
        ('MySQL EXPLAIN and EXPLAIN ANALYZE','https://dev.mysql.com/doc/refman/8.0/en/explain.html'),
        ('MySQL comparison operators','https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html'),
    ]:source_link(doc.add_paragraph(),title,url)
    para('Project evidence: docs/member-b/evidence/optimization/. The separate research note links each source to the project decision and identifies the boundary between documented behavior and project-specific inference.')
    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            if '{CHECK_COUNT}' in run.text:run.text=run.text.replace('{CHECK_COUNT}',str(CHECK_COUNT))
    buffer=BytesIO();doc.save(buffer)
    payload=buffer.getvalue()
    if write:publish({OUT/'database-design.docx':payload})
    return payload


if __name__=='__main__':
    files=write_markdown(write=False)
    fingerprint=SCHEMA['sha256']
    files[OUT/'database-design.docx']=build_word(write=False)
    if fingerprint!=SCHEMA['sha256']:raise ValueError('SQL source changed during report generation')
    publish(files)
    print('Created Member B report and supporting text.')
