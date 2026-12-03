import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('ios_smoke_progress.py')
NAME = 'licensed playback smoke starts, advances and pauses'

class ProgressTest(unittest.TestCase):
    def run_case(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / 'fake.py'
            report = Path(tmp) / 'report.json'
            fake.write_text('''import json, sys, time\nmode, path, name = sys.argv[1:]\nprint("PRIVATE_LICENSE_SENTINEL", flush=True)\nif mode == "failure": sys.exit(17)\nprint("Waiting for VM Service port to be available...", flush=True)\nprint("test 1: Finding the correct isolate with the integration test service extension", flush=True)\nwith open(path, "w") as f:\n f.write(json.dumps({"type":"testStart","test":{"id":2,"name":name}})+"\\n"); f.flush()\n if mode != "stall":\n  f.write(json.dumps({"type":"testDone","testID":2,"result":"success","skipped":mode == "skip"})+"\\n"); f.write(json.dumps({"type":"done","success":True})+"\\n"); f.flush()\n if mode == "stall": time.sleep(30)\n''')
            return subprocess.run([sys.executable, str(SCRIPT), '--report', str(report), '--name', NAME, '--timeout', '1', '--', sys.executable, str(fake), mode, str(report), NAME], capture_output=True, text=True, timeout=8)
    def test_pass(self):
        p = self.run_case('pass')
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for marker in ('installed and launched: observed', 'Flutter attachment: observed', 'named test: passed'):
            self.assertIn(marker, p.stdout)
    def test_skip(self):
        p = self.run_case('skip')
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn('named test: skipped', p.stdout)
    def test_failure_is_preserved_and_output_is_redacted(self):
        p = self.run_case('failure')
        self.assertEqual(p.returncode, 17)
        self.assertNotIn('PRIVATE_LICENSE_SENTINEL', p.stdout + p.stderr)
        self.assertIn('Flutter attachment: unknown', p.stdout)
        self.assertIn('named test result: unknown', p.stdout)
    def test_stall(self):
        p = self.run_case('stall')
        self.assertEqual(p.returncode, 124, p.stdout + p.stderr)
        self.assertIn('named test: started', p.stdout)
        self.assertIn('deadline', p.stdout)

if __name__ == '__main__': unittest.main()
