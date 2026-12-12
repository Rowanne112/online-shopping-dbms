"""Regression checks for the current input, frozen history and normalization."""
import copy
import tempfile
import unittest
from pathlib import Path

from build_models import (
    ROOT, inventory, normalized, parse_legacy_schema, parse_schema, validate_schema,
)
from model_rules import address_trigger
from schema_sql import ddl
from sql_utils import canonical_sql


canon = canonical_sql


def contract(schema):
    """Compare definitions, excluding provenance and descriptive comments."""
    return {
        'tables': {name: {
            'columns': [(c['name'], c['type'], c['mandatory'], c['identity'], c['default']) for c in t['columns']],
            'keys': {k['name']: k['columns'] for k in t['keys']},
            'checks': {c['name']: canon(c['expression']) for c in t['checks']},
        } for name, t in schema['tables'].items()},
        'FKs': {r['name']: (r['parent'], r['child'], r['parent_columns'], r['child_columns'], r['delete']) for r in schema['references']},
        'indexes': {i['name']: (i['table'], i['columns']) for i in schema['indexes']},
        'views': {v['name']: canon(v['query']) for v in schema['views']},
        'triggers': {t['name']: (t['table'], t['time'], t['event'], canon(t['sql'])) for t in schema['triggers']},
    }


class SchemaContractTests(unittest.TestCase):
    def test_default_input_is_integrated_3nf(self):
        schema = parse_schema()
        self.assertEqual(schema['source'], 'sql/online_shopping.sql')
        self.assertEqual(inventory(schema), dict(tables=11, columns=64, foreign_keys=14,
            unique_keys=7, checks=12, indexes=7, views=2, triggers=1))

    def test_legacy_input_is_frozen_and_explicit(self):
        schema = parse_legacy_schema()
        self.assertEqual(inventory(schema)['columns'], 67)
        self.assertIn('history/2026-12-03', schema['source'])
        self.assertEqual(schema['variant'], 'legacy67')

    def test_current_normalization_is_idempotent_and_nonmutating(self):
        schema = parse_schema()
        before = copy.deepcopy(schema)
        self.assertEqual(normalized(schema), schema)
        self.assertEqual(normalized(normalized(schema)), schema)
        self.assertEqual(schema, before)

    def test_legacy_transformation_matches_independent_current_sql(self):
        converted = normalized(parse_legacy_schema())
        self.assertEqual(contract(converted), contract(parse_schema()))
        self.assertEqual(normalized(converted), converted)

    def test_review_ddl_round_trips_the_current_contract(self):
        current = parse_schema()
        temporary_root = ROOT / '.local/member-b/contract-tests'
        temporary_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=temporary_root) as folder:
            self.assertTrue(Path(folder).resolve().is_relative_to(temporary_root.resolve()))
            path = Path(folder) / 'review.sql'
            path.write_text(ddl(current, 'member_b_test'), encoding='utf-8')
            self.assertEqual(contract(parse_schema(path)), contract(current))

    def test_trigger_factory_matches_authoritative_c_definition(self):
        expected = parse_schema()['triggers'][0]['sql']
        self.assertEqual(canon(address_trigger()), canon(expected))
        self.assertEqual(address_trigger().count('AS BINARY'), 10)

    def test_duplicate_names_are_rejected_even_when_counts_match(self):
        schema = parse_schema()
        schema['indexes'][1] = copy.deepcopy(schema['indexes'][0])
        with self.assertRaisesRegex(ValueError, 'Duplicate index'):
            validate_schema(schema)


if __name__ == '__main__':
    unittest.main()
