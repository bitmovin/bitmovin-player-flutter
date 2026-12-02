"""Decide whether changed paths require the licensed playback smoke test.

Reads repository-relative paths from stdin, NUL-delimited as written by
`git diff -z --name-only` (newline-delimited input is also accepted), and
prints `true` when any of them is in scope, otherwise `false`. The `Playback
smoke` workflow uses the result to skip the device jobs on pull requests that
cannot change playback, while still reporting its required result check.

The rule is deny-by-default: every path is in scope unless it matches the
short list below of files that cannot affect the built app. A new or unknown
path therefore runs the smoke test instead of silently skipping it.
"""

import sys

# Files that cannot change what the example app builds or plays.
SKIP_EXACT = frozenset(
    {
        "LICENSE",
        ".gitignore",
        ".swiftlint.yml",
        "analysis_options.yaml",
        # Local developer tooling (Husky hook, Homebrew linters)
        "package.json",
        "package-lock.json",
        "Brewfile",
        "Brewfile.lock.json",
    }
)
SKIP_PREFIXES = ("doc/", ".husky/", ".github/", "scripts/")
SKIP_SUFFIXES = (".md",)

# Exceptions inside the skipped prefixes that do affect the smoke run.
KEEP_EXACT = frozenset(
    {
        ".github/workflows/playback-smoke.yml",
        "scripts/check_playback_smoke.py",
        "scripts/playback_smoke_scope.py",
    }
)
KEEP_PREFIXES = (".github/actions/",)


def in_scope(path):
    if path in KEEP_EXACT or path.startswith(KEEP_PREFIXES):
        return True
    if path in SKIP_EXACT or path.startswith(SKIP_PREFIXES) or path.endswith(SKIP_SUFFIXES):
        return False
    return True


def read_paths(data):
    text = data.decode("utf-8", "surrogateescape")
    separator = "\0" if "\0" in text else "\n"
    return [path for path in text.split(separator) if path]


def main():
    paths = read_paths(sys.stdin.buffer.read())
    print("true" if any(in_scope(path) for path in paths) else "false")


if __name__ == "__main__":
    main()
