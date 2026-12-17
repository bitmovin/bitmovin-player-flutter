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
            fake.write_text('''import json, sys, time, subprocess\nmode, path, name = sys.argv[1:]\nif mode == "child-stall":\n child = subprocess.Popen([sys.executable, "-c", "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(30)"])\n open(path + ".pid", "w").write(str(child.pid))\n time.sleep(30)\nprint("PRIVATE_LICENSE_SENTINEL", flush=True)\nif mode == "failure": sys.exit(17)\nif mode == "impostor":\n print("[ +1 ms] executing: xcrun simctl launch OTHER example.app", flush=True)\n print("[ +1 ms] executing: xcrun simctl list DEVICE launch", flush=True)\n time.sleep(30)\nprint("[ +2 ms] Xcode build done. 320.4s", flush=True)\nprint("[ +1 ms] executing: /usr/bin/arch -arm64e xcrun simctl launch DEVICE example.app", flush=True)\nif mode == "launch-stall": time.sleep(30)\nprint("Waiting for VM Service port to be available...", flush=True)\nprint("test 1: Finding the correct isolate with the integration test service extension", flush=True)\nwith open(path, "w") as f:\n f.write(json.dumps({"type":"testStart","test":{"id":2,"name":name}})+"\\n"); f.flush()\n if mode != "stall":\n  f.write(json.dumps({"type":"testDone","testID":2,"result":"success","skipped":mode == "skip"})+"\\n"); f.write(json.dumps({"type":"done","success":True})+"\\n"); f.flush()\n if mode == "stall": time.sleep(30)\n''')
            result = subprocess.run([sys.executable, str(SCRIPT), '--report', str(report), '--name', NAME, '--timeout', '1', '--', sys.executable, str(fake), mode, str(report), NAME], capture_output=True, text=True, timeout=8, env={**os.environ, 'SIMULATOR_UDID': 'DEVICE'})
            if mode == 'child-stall':
                pid = int(Path(str(report) + '.pid').read_text())
                try:
                    os.kill(pid, 0)
                    result.child_alive = True
                except ProcessLookupError:
                    result.child_alive = False
                finally:
                    try:
                        os.kill(pid, 9)
                    except ProcessLookupError:
                        pass
            return result
    def test_pass(self):
        p = self.run_case('pass')
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for marker in ('Xcode build: completed', 'simulator installation: completed', 'simulator launch: returned', 'Flutter attachment: observed', 'named test: passed'):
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
    def test_unrelated_commands_do_not_claim_install_or_launch(self):
        p = self.run_case('impostor')
        self.assertIn('simulator installation: unknown', p.stdout)
        self.assertIn('simulator launch attempt: unknown', p.stdout)
    def test_stalled_launch_reports_install_and_attempt_without_return(self):
        p = self.run_case('launch-stall')
        self.assertEqual(p.returncode, 124, p.stdout + p.stderr)
        self.assertIn('Xcode build: completed', p.stdout)
        self.assertIn('simulator installation: completed', p.stdout)
        self.assertIn('simulator launch: attempted', p.stdout)
        self.assertIn('simulator launch: unknown', p.stdout)
        self.assertIn('Flutter attachment: unknown', p.stdout)
    def test_stall_kills_a_child_that_ignores_sigterm(self):
        p = self.run_case('child-stall')
        self.assertEqual(p.returncode, 124)
        self.assertFalse(p.child_alive)
    def test_stall(self):
        p = self.run_case('stall')
        self.assertEqual(p.returncode, 124, p.stdout + p.stderr)
        self.assertIn('named test: started', p.stdout)
        self.assertIn('deadline', p.stdout)

if __name__ == '__main__': unittest.main()
