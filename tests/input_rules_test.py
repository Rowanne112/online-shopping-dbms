"""Pure PHP input boundary checks; no database or HTTP mutations."""
import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InputRulesTests(unittest.TestCase):
    def validate(self, **overrides):
        fields = dict(username='boundary_user', password='StrongPass123!',
                      confirm='StrongPass123!', phone='13800009999', email='')
        fields.update(overrides)
        script = ("require 'web/includes/auth_functions.php'; "
                  "$f=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR); "
                  "echo registration_error($f);")
        result = subprocess.run([os.getenv('PHP_BIN', 'php'), '-r', script],
                                input=json.dumps(fields), cwd=ROOT, text=True,
                                capture_output=True, encoding='utf-8', check=True)
        self.assertEqual(result.stderr, '')
        return result.stdout

    def test_password_counts_characters_as_well_as_bytes(self):
        for password in ['abc1234', '桃润笔', '😀😀😀😀']:
            with self.subTest(password=password):
                self.assertNotEqual(self.validate(password=password, confirm=password), '')

    def test_utf8_password_boundaries_and_spaces(self):
        for password in ['a'*8, 'a'*72, '好'*8, '好'*24, 'é'*36, ' abcdef ']:
            with self.subTest(password=password):
                self.assertEqual(self.validate(password=password, confirm=password), '')
        for password in ['a'*73, '好'*25, 'a'*71+'😀', '12345678\0']:
            with self.subTest(password=password):
                self.assertNotEqual(self.validate(password=password, confirm=password), '')

    def test_phone_accepts_only_documented_digit_format(self):
        for phone in ['1234567', '13800009999', '+8613800009999', '+'+'1'*15]:
            with self.subTest(phone=phone):
                self.assertEqual(self.validate(phone=phone), '')
        for phone in ['123456', '0'*11, '123---', '+()123---', '12 34567',
                      '++1234567', '1'*16, '+01234567', '13800009999\n']:
            with self.subTest(phone=phone):
                self.assertNotEqual(self.validate(phone=phone), '')


if __name__ == '__main__':
    unittest.main(verbosity=2)
