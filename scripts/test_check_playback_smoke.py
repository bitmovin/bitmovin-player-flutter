import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parent / "check_playback_smoke.py"
NAME = "licensed playback smoke starts, advances and pauses"


def start(test_id, name):
    return {"type": "testStart", "test": {"id": test_id, "name": name}}


def done(test_id, result="success", skipped=False, hidden=False):
    return {"type": "testDone", "testID": test_id, "result": result, "skipped": skipped, "hidden": hidden}


LOADING = [start(1, "loading playback_smoke_test.dart"), done(1, hidden=True)]
FINISHED = {"type": "done", "success": True}


class CheckPlaybackSmokeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.report = Path(self.directory.name) / "report.json"

    def run_check(self, events):
        self.report.write_text("\n".join(json.dumps(event) for event in events) + "\n")
        return subprocess.run([sys.executable, str(SCRIPT), str(self.report), NAME], capture_output=True, text=True)

    def assert_fails(self, events, message):
        result = self.run_check(events)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)

    def test_passes_when_named_test_succeeds(self):
        result = self.run_check(LOADING + [start(2, NAME), done(2), FINISHED])
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fails_without_report(self):
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.report), NAME], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing", result.stderr)

    def test_fails_when_test_did_not_run(self):
        self.assert_fails(LOADING + [FINISHED], "found 0")

    def test_fails_when_test_skipped(self):
        self.assert_fails(LOADING + [start(2, NAME), done(2, skipped=True), FINISHED], "skipped")

    def test_fails_when_test_failed(self):
        self.assert_fails(LOADING + [start(2, NAME), done(2, result="failure"), {"type": "done", "success": False}], "'failure'")

    def test_reports_safe_timeout_diagnostics_without_native_message(self):
        event = {"type": "error", "testID": 2, "error":
                 "Playback smoke: source ready did not happen within 60s. "
                 "Player errors: ErrorEvent(123): private-license-key"}
        result = self.run_check(LOADING + [start(2, NAME), event, done(2, result="failure"), {"type": "done", "success": False}])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source ready did not happen within 60s", result.stderr)
        self.assertIn("error codes: 123", result.stderr)
        self.assertNotIn("private-license-key", result.stderr)

    def test_fails_when_run_interrupted(self):
        self.assert_fails(LOADING + [start(2, NAME)], "interrupted")

    def test_fails_when_test_never_finished(self):
        self.assert_fails(LOADING + [start(2, NAME), FINISHED], "never finished")

    def test_fails_when_other_test_failed(self):
        self.assert_fails(LOADING + [start(2, NAME), done(2), start(3, "other"), done(3, result="error"), FINISHED], "other")

    def test_fails_when_run_not_successful(self):
        self.assert_fails(LOADING + [start(2, NAME), done(2), {"type": "done", "success": False}], "did not report success")

    def test_fails_on_invalid_json(self):
        self.report.write_text("not json\n")
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.report), NAME], capture_output=True, text=True)
        self.assertIn("not valid JSON", result.stderr)


if __name__ == "__main__":
    unittest.main()
