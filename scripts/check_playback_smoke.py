#!/usr/bin/env python3
"""Require a passed, non-skipped playback smoke test in a Flutter JSON report.

`flutter test --file-reporter json:<path>` writes one JSON event per line.
A green exit code alone does not prove the assertion ran, so this check fails
when the report is missing, incomplete, or the named test was skipped,
failed, or never started.
"""
import json
import re
import sys
from pathlib import Path


def check(report_path, test_name):
    path = Path(report_path)
    if not path.is_file():
        return f"Playback smoke report {path} is missing"

    starts = {}
    results = {}
    errors = {}
    done = None
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            return f"{path}:{number} is not valid JSON"
        kind = event.get("type")
        if kind == "testStart":
            test = event.get("test", {})
            starts[test.get("id")] = test.get("name", "")
        elif kind == "testDone":
            results[event.get("testID")] = event
        elif kind == "error":
            errors.setdefault(event.get("testID"), []).append(event.get("error", ""))
        elif kind == "done":
            done = event

    if done is None:
        return "Playback smoke report has no completion event; the run was interrupted"

    matching = [
        test_id for test_id, name in starts.items()
        if name == test_name or name.endswith(" " + test_name)
    ]
    if len(matching) != 1:
        return f"Expected exactly one test named {test_name!r}, found {len(matching)}"

    result = results.get(matching[0])
    if result is None:
        return f"Test {test_name!r} started but never finished"
    if result.get("skipped"):
        return f"Test {test_name!r} was skipped"
    if result.get("result") != "success":
        details = []
        for error in errors.get(matching[0], []):
            # Only emit the test's fixed timeout fields and numeric error codes;
            # native error messages may contain sensitive values.
            timeout = re.search(
                r"Playback smoke: (source ready|playback advancing by 3\.0s|pause) "
                r"did not happen within (\d{1,4})s\.", error,
            )
            if timeout:
                details.append(f"{timeout.group(1)} did not happen within {timeout.group(2)}s")
                codes = re.findall(r"\b\w*ErrorEvent\((-?\d+)\)", error)
                if codes:
                    details.append(f"player error codes: {', '.join(codes)}")
        suffix = f"; {'; '.join(details)}" if details else ""
        return f"Test {test_name!r} finished with result {result.get('result')!r}{suffix}"

    failed = [
        starts.get(test_id, str(test_id)) for test_id, event in results.items()
        if not event.get("hidden") and event.get("result") != "success"
    ]
    if failed:
        return f"Other tests did not pass: {', '.join(failed)}"
    if done.get("success") is not True:
        return "Flutter test run did not report success"
    return None


def main(argv):
    if len(argv) != 3:
        sys.exit("Usage: check_playback_smoke.py REPORT.json TEST_NAME")
    error = check(argv[1], argv[2])
    if error:
        sys.exit(error)
    print(f"Verified playback smoke test {argv[2]!r} ran and passed")


if __name__ == "__main__":
    main(sys.argv)
