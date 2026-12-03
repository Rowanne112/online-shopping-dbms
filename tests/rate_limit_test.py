"""Exercise the actual file lock with concurrent PHP processes."""
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import unittest
from pathlib import Path
import tempfile
import json
import hashlib
import time

from test_environment import ROOT


class RateLimitTests(unittest.TestCase):
    def setUp(self):
        parent=ROOT/'.local'/'audit'
        parent.mkdir(parents=True,exist_ok=True)
        self.temporary=tempfile.TemporaryDirectory(prefix='rate-unit-',dir=parent)
        self.directory=Path(self.temporary.name).resolve()
        self.assertTrue(self.directory.is_relative_to(parent.resolve()))
        self.addCleanup(self.temporary.cleanup)
        self.env=os.environ.copy()
        self.env['LOGIN_RATE_LIMIT_DIR']=str(self.directory)
        self.path=self.directory/(hashlib.sha256(b'127.0.0.1').hexdigest()+'.json')

    def php(self,code):
        script="$_SERVER['REMOTE_ADDR']='127.0.0.1'; require 'web/includes/login_rate_limit.php'; "+code
        result=subprocess.run([os.environ['PHP_BIN'],'-r',script],cwd=ROOT,env=self.env,
                              text=True,capture_output=True,check=True)
        self.assertEqual(result.stderr,'')
        return json.loads(result.stdout)

    def reserve(self):
        result=self.php("echo json_encode(login_rate_reserve('race_user'));")
        self.assertIsInstance(result,dict)
        return result

    def complete(self,reservation,outcome):
        self.php("login_rate_complete('"+reservation['ticket']+"','"+outcome+"'); echo 'null';")

    def test_parallel_reservations_cannot_bypass_per_user_limit(self):
        def reserve(_):
            return self.reserve()['retry_after']
        with ThreadPoolExecutor(max_workers=6) as executor:
            results=list(executor.map(reserve,range(12)))
        self.assertEqual(results.count(0),5)
        self.assertEqual(sum(1 for result in results if result>0),7)

    def test_success_preserves_other_pending_failures(self):
        pending=[self.reserve() for _ in range(5)]
        self.complete(pending[0],'success')
        for item in pending[1:]: self.complete(item,'failure')
        self.assertEqual(self.reserve()['retry_after'],0)
        self.assertGreater(self.reserve()['retry_after'],0)

    def test_prior_window_settlement_cannot_release_new_window(self):
        old=self.reserve()
        state=json.loads(self.path.read_text())
        state['start']=int(time.time())-901
        self.path.write_text(json.dumps(state))
        self.reserve()
        self.complete(old,'unavailable')
        for _ in range(4): self.assertEqual(self.reserve()['retry_after'],0)
        self.assertGreater(self.reserve()['retry_after'],0)

    def test_existing_empty_state_fails_closed(self):
        self.path.write_text('')
        result=self.php("try { login_rate_reserve('race_user'); echo '\"accepted\"'; } catch (RuntimeException $e) { echo '\"blocked\"'; }")
        self.assertEqual(result,'blocked')

    def test_blocked_request_preserves_committed_state(self):
        for _ in range(5): self.reserve()
        before=self.path.read_bytes()
        os.utime(self.path,(time.time()-86400,time.time()-86400))
        old_time=self.path.stat().st_mtime_ns
        self.assertGreater(self.reserve()['retry_after'],0)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(self.path.stat().st_mtime_ns,old_time)
