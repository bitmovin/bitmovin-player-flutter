#!/usr/bin/env python3
"""Run Flutter with a deadline, exposing only fixed, non-sensitive milestones."""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--report', required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--timeout', type=float, required=True)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command or args.timeout <= 0:
        parser.error('a command and positive timeout are required')
    seen = set()
    lock = threading.Lock()
    def milestone(key, message):
        with lock:
            if key not in seen:
                seen.add(key)
                print(message, flush=True)
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, errors='replace', start_new_session=True)
    # Flutter 3.44 emits this command only after its simctl install returns.
    # Match the command and this job's UDID, not arbitrary simulator log text.
    device = os.environ.get('SIMULATOR_UDID', '')
    launch_command = re.compile(
        r'^\[[^]\r\n]*\]\s*executing: /usr/bin/arch -arm64e xcrun simctl launch '
        + re.escape(device) + r'\s+\S+' if device else r'(?!)'
    )
    def read_output():
        for line in process.stdout:
            if re.search(r'\bXcode build done\.', line):
                milestone('build', 'Xcode build: completed')
            if launch_command.search(line):
                milestone('install', 'simulator installation: completed')
                milestone('attempt', 'simulator launch: attempted')
            if 'Waiting for VM Service port to be available...' in line:
                milestone('launch', 'simulator launch: returned')
            if 'Finding the correct isolate with the integration test service extension' in line:
                milestone('attach', 'Flutter attachment: observed')
    reader = threading.Thread(target=read_output, daemon=True)
    reader.start()
    deadline = time.monotonic() + args.timeout
    timed_out = False
    def read_report():
        try:
            lines = Path(args.report).read_text().splitlines()
        except (OSError, UnicodeError):
            return
        matching = set()
        for line in lines:
            try:
                event = json.loads(line)
            except (ValueError, TypeError):
                continue
            if event.get('type') == 'testStart':
                test = event.get('test', {})
                name = test.get('name', '')
                if name == args.name or name.endswith(' ' + args.name):
                    matching.add(test.get('id'))
                    milestone('started', 'named test: started')
            elif event.get('type') == 'testDone' and event.get('testID') in matching:
                if event.get('skipped'):
                    milestone('result', 'named test: skipped')
                elif event.get('result') == 'success':
                    milestone('result', 'named test: passed')
                else:
                    milestone('result', 'named test: failed')
    while process.poll() is None:
        read_report()
        if time.monotonic() >= deadline:
            timed_out = True
            print('Playback smoke deadline reached', flush=True)
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            # The group leader may exit before a child that ignores SIGTERM.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            break
        time.sleep(0.2)
    reader.join(timeout=2)
    read_report()
    for key, message in [('build', 'Xcode build: unknown'),
                         ('install', 'simulator installation: unknown'),
                         ('attempt', 'simulator launch attempt: unknown'),
                         ('launch', 'simulator launch: unknown'),
                         ('attach', 'Flutter attachment: unknown'),
                         ('started', 'named test started: unknown'),
                         ('result', 'named test result: unknown')]:
        milestone(key, message)
    if timed_out:
        return 124
    return process.returncode if process.returncode >= 0 else 128 - process.returncode

if __name__ == '__main__':
    sys.exit(main())
