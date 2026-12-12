"""Regression cases for real parser, comparison and publication failures."""
import copy
import importlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import artifact_io
from schema_contract import ROOT, normalized, parse_schema, parse_legacy_schema, validate_schema
from sql_utils import canonical_sql, fixture_columns, parts, rebind_database, statements
from test_schema_contract import contract


class WorkspaceCase(unittest.TestCase):
    def setUp(self):
        parent=ROOT/'.local/member-b/regression-tests'
        parent.mkdir(parents=True,exist_ok=True)
        self.temporary=tempfile.TemporaryDirectory(dir=parent)
        self.folder=Path(self.temporary.name)
        self.assertTrue(self.folder.resolve().is_relative_to(parent.resolve()))
        self.addCleanup(self.temporary.cleanup)


class SqlBoundaryTests(WorkspaceCase):
    def test_literals_keep_case_spaces_and_statement_punctuation(self):
        for first,second in [("DEFAULT 'Ab C'","DEFAULT 'ab c'"),("DEFAULT 'a b'","DEFAULT 'ab'"),("SELECT 'a; b'","SELECT 'a;b'")]:
            with self.subTest(first=first):self.assertNotEqual(canonical_sql(first),canonical_sql(second))

    def test_canonical_form_preserves_identifier_boundaries(self):
        self.assertNotEqual(canonical_sql('a b'),canonical_sql('ab'))
        self.assertEqual(canonical_sql(' SELECT `user` /* note */ . USER_ID '),canonical_sql('select user.user_id'))

    def test_lists_handle_quoted_commas_parentheses_and_doubled_quotes(self):
        self.assertEqual(parts("decimal(10,2), enum('a,b','c''d','(e)'), x"),['decimal(10,2)',"enum('a,b','c''d','(e)')",'x'])

    def test_even_backslash_run_does_not_escape_the_closing_quote(self):
        self.assertEqual(parts(r"'C:\\', next"),[r"'C:\\'",'next'])

    def test_invalid_lists_are_rejected(self):
        for text in ["'unterminated",'a,','a,,b','(a,b','a),b','/* no end','`no end']:
            with self.subTest(text=text),self.assertRaises(ValueError):parts(text)

    def test_statement_delimiters_inside_literals_are_not_split(self):
        self.assertEqual(statements("SELECT 'a;b'; SELECT 'c//d';"),["SELECT 'a;b'","SELECT 'c//d'"])

    def test_trigger_block_and_fixture_marker_in_a_literal(self):
        text="DELIMITER //\nCREATE TRIGGER t BEFORE UPDATE ON a FOR EACH ROW BEGIN SET @x='; //'; END//\nDELIMITER ;\nSELECT '-- DEMO DATA ONLY:';\n-- DEMO DATA ONLY:\nINSERT INTO a(x) VALUES(1);"
        result=statements(text)
        self.assertEqual(len(result),2)
        self.assertTrue(result[0].endswith('END'))
        self.assertEqual(result[1],"SELECT '-- DEMO DATA ONLY:'")

    def test_unclosed_directives_and_executable_comments_are_refused(self):
        for text in ['SELECT 1', 'DELIMITER //\nSELECT 1//', 'DELIMITER $$\nSELECT 1$$', '/*! SELECT 1 */;']:
            with self.subTest(text=text),self.assertRaises(ValueError):statements(text)

    def test_database_rename_leaves_strings_and_comments_unchanged(self):
        source="CREATE DATABASE IF NOT EXISTS online_shopping CHARACTER SET utf8mb4; USE online_shopping; SELECT online_shopping.a, 'online_shopping'; -- online_shopping\n"
        result=rebind_database(source,'online_shopping','member_b_scratch')
        self.assertIn("'online_shopping'",result)
        self.assertIn('-- online_shopping',result)
        self.assertIn('USE member_b_scratch',result)
        self.assertIn('member_b_scratch.a',result)

    def test_unsafe_database_name_is_refused(self):
        for name in ['a;DROP DATABASE a','a`','a'*65,'1bad']:
            with self.subTest(name=name),self.assertRaises(ValueError):rebind_database('USE online_shopping;','online_shopping',name)

    def test_fixture_headers_ignore_insert_text_in_comments_and_values(self):
        source="-- INSERT INTO fake(x) VALUES(1);\nINSERT INTO `user` (user_id, username) VALUES(1,'INSERT INTO fake(x)');"
        self.assertEqual(fixture_columns(source),{'user':{'user_id','username'}})

    def test_invalid_and_inconsistent_fixture_headers_are_refused(self):
        for text in ['INSERT INTO t VALUES(1);','INSERT INTO t(a,) VALUES(1);','INSERT INTO t(a,a) VALUES(1,2);','INSERT INTO t(a) VALUES(1); INSERT INTO t(b) VALUES(2);']:
            with self.subTest(text=text),self.assertRaises(ValueError):fixture_columns(text)

    def test_typed_fixture_rows_keep_null_text_and_unicode_separators_distinct(self):
        from verify_optimization import group_fixture_rows
        actual='["user",null,"a\u2028b"]\n["user","NULL","a\\nb"]\n'
        rows=group_fixture_rows(actual,['user'])['user']
        self.assertEqual(len(rows),2)
        self.assertNotEqual(rows[0],rows[1])
        self.assertEqual(json.loads(rows[0])[2],'a\u2028b')


class SchemaFailureTests(WorkspaceCase):
    @classmethod
    def setUpClass(cls):
        cls.source=(ROOT/'sql/online_shopping.sql').read_text(encoding='utf-8')
        cls.schema=parse_schema()

    def parse(self,text):
        path=self.folder/'schema.sql';path.write_text(text,encoding='utf-8')
        return parse_schema(path)

    def test_duplicate_table_definition_is_not_overwritten(self):
        head=self.source[self.source.index('CREATE TABLE category'):self.source.index('CREATE TABLE product')]
        with self.assertRaisesRegex(ValueError,'Duplicate table'):
            self.parse(self.source.replace('-- DEMO DATA ONLY:',head+'\n-- DEMO DATA ONLY:',1))

    def test_duplicate_columns_and_primary_keys_are_refused(self):
        with self.assertRaisesRegex(ValueError,'Duplicate column'):
            self.parse(self.source.replace('seller_id INT NOT NULL','product_id INT NOT NULL',1))
        with self.assertRaisesRegex(ValueError,'Duplicate primary'):
            self.parse(self.source.replace('-- DEMO DATA ONLY:','ALTER TABLE product ADD PRIMARY KEY(product_id);\n-- DEMO DATA ONLY:',1))

    def test_unknown_alter_clauses_are_not_silently_ignored(self):
        for clause in ['DROP COLUMN description','ADD COLUMN ignored INT','MODIFY title VARCHAR(500) NOT NULL','ENGINE=MyISAM']:
            with self.subTest(clause=clause),self.assertRaisesRegex(ValueError,'Unsupported ALTER'):
                self.parse(self.source.replace('-- DEMO DATA ONLY:','ALTER TABLE product '+clause+';\n-- DEMO DATA ONLY:',1))

    def test_column_comment_cannot_set_nullability_or_default(self):
        result=self.parse(self.source.replace('email VARCHAR(254) NULL',"email VARCHAR(254) NULL COMMENT 'NOT NULL DEFAULT x; -- DEMO DATA ONLY:'",1))
        email=next(c for c in result['tables']['user']['columns'] if c['name']=='email')
        self.assertFalse(email['mandatory']);self.assertIsNone(email['default'])

    def test_unknown_column_modifiers_fail_before_generation(self):
        for modifier in ['UNSIGNED','INVISIBLE','ON UPDATE CURRENT_TIMESTAMP']:
            with self.subTest(modifier=modifier),self.assertRaises(ValueError):
                self.parse(self.source.replace('stock INT NOT NULL DEFAULT 0','stock INT NOT NULL DEFAULT 0 '+modifier,1))

    def test_keyword_whitespace_and_case_do_not_change_the_contract(self):
        result=self.parse(self.source.replace('ADD PRIMARY KEY','add\n primary\tkey').replace('FOREIGN KEY','FOREIGN\tKEY'))
        self.assertEqual(contract(result),contract(self.schema))

    def test_invalid_datatype_parameters_are_refused(self):
        for datatype in ['varchar(0)','decimal(0,0)','decimal(10,11)',"enum('same','same')",'int;DROP TABLE product']:
            schema=copy.deepcopy(self.schema);schema['tables']['product']['columns'][5]['type']=datatype
            with self.subTest(datatype=datatype),self.assertRaises(ValueError):validate_schema(schema)

    def test_use_cannot_switch_to_an_unrelated_database(self):
        with self.assertRaisesRegex(ValueError,'USE does not match'):
            self.parse(self.source.replace('USE online_shopping','USE unrelated',1))

    def test_duplicate_default_and_null_modifiers_are_refused(self):
        for suffix in ['DEFAULT 2','NULL']:
            with self.subTest(suffix=suffix),self.assertRaises(ValueError):
                self.parse(self.source.replace('stock INT NOT NULL DEFAULT 0','stock INT NOT NULL DEFAULT 0 '+suffix,1))

    def test_no_trailing_newline_and_crlf_inputs_have_the_same_contract(self):
        self.assertEqual(contract(self.parse(self.source.rstrip())),contract(self.schema))
        self.assertEqual(contract(self.parse(self.source.replace('\n','\r\n'))),contract(self.schema))

    def test_cached_result_is_not_shared_between_callers(self):
        first=parse_schema();first['tables']['product']['columns'][0]['name']='changed'
        self.assertEqual(parse_schema()['tables']['product']['columns'][0]['name'],'product_id')

    def test_content_change_invalidates_cache_even_with_preserved_mtime(self):
        path=self.folder/'schema.sql';path.write_text(self.source,encoding='utf-8')
        before=parse_schema(path);stamp=path.stat()
        path.write_text(self.source.replace('Registered customers','Registered accounts'),encoding='utf-8')
        os.utime(path,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
        after=parse_schema(path)
        self.assertNotEqual(before['sha256'],after['sha256'])
        self.assertIn('Registered accounts',after['tables']['user']['comment'])

    def test_cached_content_keeps_each_files_own_provenance(self):
        path=self.folder/'schema.sql';path.write_text(self.source,encoding='utf-8')
        self.assertNotEqual(parse_schema(path)['source'],parse_schema()['source'])

    def test_validation_does_not_mutate_a_schema_without_variant_tag(self):
        schema=copy.deepcopy(self.schema);schema.pop('variant');before=copy.deepcopy(schema)
        validate_schema(schema);normalized(schema)
        self.assertEqual(schema,before)

    def test_normalization_uses_view_names_instead_of_positions(self):
        legacy=parse_legacy_schema();legacy['views'].reverse();before=copy.deepcopy(legacy)
        self.assertEqual(contract(normalized(legacy)),contract(self.schema))
        self.assertEqual(legacy,before)

    def test_invalid_keys_references_and_indexes_are_refused(self):
        def unknown_key(s):s['tables']['product']['keys'][0]['columns']=['missing']
        def nullable_pk(s):s['tables']['product']['columns'][0]['mandatory']=False
        def tuple_arity(s):s['references'][0]['child_columns'].append('category_id')
        def unknown_table(s):s['references'][0]['parent']='missing'
        def unknown_index_column(s):s['indexes'][0]['columns']=['missing']
        def duplicate_column(s):s['tables']['product']['columns'][1]['name']='product_id'
        def bad_identity(s):s['tables']['product']['columns'][1]['identity']=True
        def overlong_key(s):s['tables']['product']['keys'][1]['name']='x'*65
        for change in [unknown_key,nullable_pk,tuple_arity,unknown_table,unknown_index_column,duplicate_column,bad_identity,overlong_key]:
            schema=copy.deepcopy(self.schema);change(schema)
            with self.subTest(change=change.__name__),self.assertRaises(ValueError):validate_schema(schema)

    def test_schema_parser_import_has_no_xml_dependency(self):
        result=subprocess.run([sys.executable,'-c',"import schema_contract,sys; assert 'lxml.etree' not in sys.modules"],cwd=ROOT,env={**os.environ,'PYTHONPATH':str(ROOT/'tools/member_b')},capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_optimized_python_cannot_import_a_disabled_auditor(self):
        result=subprocess.run([sys.executable,'-O','-c','import verify_models'],cwd=ROOT,env={**os.environ,'PYTHONPATH':str(ROOT/'tools/member_b')},capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('without Python -O',result.stderr)

    def test_native_object_codes_cannot_silently_overwrite_duplicates(self):
        from lxml import etree
        from verify_models import keyed
        elements=[etree.fromstring('<o:X xmlns:o="object" xmlns:a="attribute"><a:Code>same</a:Code></o:X>') for _ in range(2)]
        with self.assertRaisesRegex(ValueError,'duplicate native'):keyed(elements,'table')


class ArtifactFailureTests(WorkspaceCase):
    def test_unchanged_output_is_not_rewritten(self):
        path=self.folder/'a.txt';path.write_bytes(b'old');stamp=path.stat().st_mtime_ns
        self.assertEqual(artifact_io.publish({path:b'old'}),0)
        self.assertEqual(path.stat().st_mtime_ns,stamp)

    def test_staging_failure_leaves_every_original_unchanged(self):
        path=self.folder/'a';path.write_bytes(b'old')
        folder=self.folder/'directory';folder.mkdir()
        with self.assertRaises(OSError):artifact_io.publish({path:b'new',folder:b'invalid'})
        self.assertEqual(path.read_bytes(),b'old');self.assertFalse(list(self.folder.glob('.*.tmp')))

    def test_failed_second_publish_restores_first_and_removes_new_file(self):
        first=self.folder/'new';second=self.folder/'old';second.write_bytes(b'old')
        original=artifact_io.os.replace;calls=0
        def replace(source,target):
            nonlocal calls
            calls+=1
            if calls==2:raise PermissionError('Injected second publication failure')
            return original(source,target)
        with patch.object(artifact_io.os,'replace',side_effect=replace),self.assertRaises(PermissionError):
            artifact_io.publish({first:b'new',second:b'changed'})
        self.assertFalse(first.exists());self.assertEqual(second.read_bytes(),b'old')
        self.assertFalse(list(self.folder.glob('.*.tmp')))

    def test_failed_rollback_keeps_a_recovery_copy(self):
        first=self.folder/'first';second=self.folder/'second'
        first.write_bytes(b'old-first');second.write_bytes(b'old-second')
        original=artifact_io.os.replace;calls=0
        def replace(source,target):
            nonlocal calls
            calls+=1
            if calls in {2,3}:raise PermissionError('Injected I/O failure')
            return original(source,target)
        with patch.object(artifact_io.os,'replace',side_effect=replace),self.assertRaisesRegex(RuntimeError,'retained recovery'):
            artifact_io.publish({first:b'new-first',second:b'new-second'})
        self.assertEqual(second.read_bytes(),b'old-second')
        recovery=list(self.folder.glob('.*.tmp'));self.assertEqual(len(recovery),1)
        self.assertEqual(recovery[0].read_bytes(),b'old-first')

    def test_report_import_does_not_read_database_or_evidence_files(self):
        import build_handoff
        with patch.object(Path,'read_bytes',side_effect=AssertionError('Unexpected import read')),patch.object(Path,'read_text',side_effect=AssertionError('Unexpected import read')):
            importlib.reload(build_handoff)

    def test_empty_success_record_cannot_build_a_report(self):
        import build_handoff
        record=json.loads((ROOT/'docs/member-b/evidence/optimization/validation.json').read_text())
        record.update(passed=0,tests=[])
        with patch.object(build_handoff.json,'loads',return_value=record),self.assertRaisesRegex(ValueError,'Incomplete'):
            build_handoff.refresh_context()

    def test_tampered_live_artifact_cannot_build_a_report(self):
        import build_handoff
        record=json.loads((ROOT/'docs/member-b/evidence/optimization/validation.json').read_text())
        record['artifact_sha256']={name:'0'*64 for name in ['explain-plans.json','catalog-explain-analyze.txt','normalized-address-indexes.txt']}
        with patch.object(build_handoff.json,'loads',return_value=record),self.assertRaisesRegex(ValueError,'artifact hash mismatch'):
            build_handoff.refresh_context()


class DiagramExportTests(WorkspaceCase):
    def setUp(self):
        super().setUp()
        import export_diagram_pdfs
        self.export=export_diagram_pdfs
        (self.folder/'diagrams').mkdir();(self.folder/'evidence').mkdir()
        for path in (ROOT/'docs/member-b/diagrams').glob('3nf-*.png'):
            shutil.copy2(path,self.folder/'diagrams'/path.name)
        self.scope=patch.object(self.export,'DOCS',self.folder)
        self.scope.start();self.addCleanup(self.scope.stop)

    def outputs(self):
        return {p.name:p.read_bytes() for p in [self.folder/'01_LDM.pdf',self.folder/'02_PDM.pdf',self.folder/'evidence/diagram-pdfs.json']}

    def test_valid_cache_skips_rendering_and_preserves_mtimes(self):
        self.assertFalse(self.export.build(quiet=True)['cached'])
        before=self.outputs();stamp=(self.folder/'01_LDM.pdf').stat().st_mtime_ns
        with patch.object(self.export,'font_pair',side_effect=AssertionError('Cache rendered unexpectedly')):
            self.assertTrue(self.export.build(quiet=True)['cached'])
        self.assertEqual(self.outputs(),before)
        self.assertEqual((self.folder/'01_LDM.pdf').stat().st_mtime_ns,stamp)

    def test_corrupted_pdf_and_metadata_are_regenerated(self):
        self.export.build(quiet=True);original=self.outputs()
        (self.folder/'01_LDM.pdf').write_bytes(b'corrupt')
        self.assertFalse(self.export.build(quiet=True)['cached'])
        self.assertEqual(self.outputs(),original)
        (self.folder/'evidence/diagram-pdfs.json').write_text('[]',encoding='utf-8')
        self.assertFalse(self.export.build(quiet=True)['cached'])
        self.assertEqual(self.outputs(),original)

    def test_missing_last_image_leaves_previous_outputs_intact(self):
        self.export.build(quiet=True);before=self.outputs()
        (self.folder/'diagrams/3nf-pdm-03.png').unlink()
        with self.assertRaises(FileNotFoundError):self.export.build(quiet=True)
        self.assertEqual(self.outputs(),before)

    def test_stale_native_audit_cannot_use_a_pdf_cache(self):
        self.export.build(quiet=True);before=self.outputs()
        with patch.object(self.export,'audit',side_effect=ValueError('Stale native source')),self.assertRaisesRegex(ValueError,'Stale native'):
            self.export.build(quiet=True)
        self.assertEqual(self.outputs(),before)


if __name__=='__main__':unittest.main()
