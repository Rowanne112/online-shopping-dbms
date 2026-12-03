"""Tests for refusal paths; never requires a shared MySQL connection."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import threading

from database_test import query
from test_environment import ROOT, assert_isolated, load_environment


class SafetyTests(unittest.TestCase):
    def test_session_directory_override_is_rejected(self):
        from test_environment import owned_directory
        parent=ROOT/'.local'/'audit'; parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='sessions-unit-',dir=parent) as temporary:
            run=Path(temporary); (run/'sessions').mkdir()
            config=dict(run_dir=str(run),session_dir=str(run/'sessions'),php_bin=os.getenv('PHP_BIN','php'))
            with patch('test_environment.load_environment',return_value=config):
                with patch.dict(os.environ,{'PHP_SESSION_DIR':str(run.parent)}):
                    with self.assertRaisesRegex(RuntimeError,'PHP_SESSION_DIR'):
                        owned_directory('session_dir')
    def test_replacement_http_service_is_rejected(self):
        from test_environment import assert_http_target
        class ForeignService(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.end_headers(); self.wfile.write(b'{}')
            def log_message(self,*args): pass
        server=ThreadingHTTPServer(('127.0.0.1',0),ForeignService)
        worker=threading.Thread(target=server.serve_forever,daemon=True); worker.start()
        url='http://127.0.0.1:'+str(server.server_port)
        config=dict(app_urls=[url],token='a'*64,run_id='b'*12,database='member_c_test_'+'b'*12,
                    server_uuid='owned',php_pids={url:123},variants={url:'demo'})
        try:
            with patch('test_environment.assert_isolated',return_value=config):
                with self.assertRaisesRegex(RuntimeError,'Refusing test mutations'):
                    assert_http_target(url)
        finally:
            server.shutdown(); server.server_close(); worker.join()
    def test_query_refuses_without_explicit_opt_in(self):
        with patch.dict(os.environ, {'MEMBER_C_TEST_ALLOW_MUTATION':'0'}):
            with self.assertRaisesRegex(RuntimeError,'Refusing test mutations'):
                query('SELECT 1')

    def test_unsafe_manifest_fields_are_rejected_before_connection(self):
        parent = ROOT/'.local'/'audit'
        parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='safety-',dir=parent) as temporary:
            directory = Path(temporary)
            data = directory/'instance'/'data'
            data.mkdir(parents=True)
            config = dict(run_id='a'*12,token='b'*64,host='127.0.0.1',port=3318,
                          database='member_c_test_'+'a'*12,data_dir=str(data),run_dir=str(directory))
            (data.parent/'member-c-test-owner.json').write_text(json.dumps(config),encoding='utf-8')
            manifest=directory/'environment.json'
            manifest.write_text(json.dumps(config),encoding='utf-8')
            environment=dict(MEMBER_C_TEST_CONFIG=str(manifest),MEMBER_C_TEST_TOKEN='b'*64,
                             MEMBER_C_TEST_ALLOW_MUTATION='1',DB_HOST='127.0.0.1',
                             DB_PORT='3318',DB_NAME=config['database'])
            for invalid in [dict(DB_HOST='remote.example'),dict(DB_PORT='3306'),
                            dict(DB_NAME='online_shopping'),dict(DB_NAME='mysql'),
                            dict(MEMBER_C_TEST_TOKEN='wrong')]:
                with self.subTest(invalid=invalid), patch.dict(os.environ,environment|invalid):
                    with patch('test_environment.raw_mysql') as connection:
                        with self.assertRaisesRegex(RuntimeError,'Refusing test mutations'):
                            assert_isolated()
                        connection.assert_not_called()
            with patch.dict(os.environ,environment):
                config['server_uuid']='owned-server'
                manifest.write_text(json.dumps(config),encoding='utf-8')
                foreign=subprocess.CompletedProcess([],0,json.dumps(
                    dict(uuid='another-server',port=3318,data=str(data))), '')
                with patch('test_environment.raw_mysql',return_value=foreign):
                    with self.assertRaisesRegex(RuntimeError,'server identity'):
                        assert_isolated()
                (data.parent/'member-c-test-owner.json').unlink()
                with self.assertRaisesRegex(RuntimeError,'owner marker'):
                    load_environment()
