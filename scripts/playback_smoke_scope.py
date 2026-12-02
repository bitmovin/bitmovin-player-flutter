"""Decide whether changed paths require the licensed playback smoke test.

Reads repository-relative paths from stdin, NUL-delimited as written by
`git diff -z --name-only` (newline-delimited input is also accepted), and
prints `true` when any of them is in scope, otherwise `false`. The `Playback smoke` workflow uses
the result to skip the device jobs on unrelated pull requests while still
reporting its required result check.
"""

import sys

EXACT_PATHS = frozenset(
    {
        # Native Player SDK versions
        "android/build.gradle",
        "ios/bitmovin_player/Package.swift",
        # Native and Dart lockfiles and native build configuration
        "example/pubspec.lock",
        "android/settings.gradle",
        "android/gradle.properties",
        "example/android/build.gradle",
        "example/android/app/build.gradle",
        "example/android/settings.gradle",
        "example/android/gradle.properties",
        "example/ios/Podfile",
        "example/ios/Podfile.lock",
        "example/ios/Runner.xcworkspace/xcshareddata/swiftpm/Package.resolved",
        "example/ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved",
        ".fvmrc",
        # The smoke test, its checks and this classifier
        "example/integration_test/playback_smoke_test.dart",
        "scripts/check_playback_smoke.py",
        "scripts/playback_smoke_scope.py",
        ".github/workflows/playback-smoke.yml",
    }
)

PREFIXES = ("player_testing/lib/",)

# Dependency lockfiles anywhere in the plugin, example app or test helpers,
# including ones a PR introduces (for example a Gradle dependency lock).
# Root tooling lockfiles (husky's package-lock.json, Brewfile.lock.json) do
# not affect the built app and stay out of scope.
LOCKFILE_ROOTS = ("android/", "ios/", "example/", "player_testing/")
LOCKFILE_SUFFIXES = (".lock", ".lockfile", "Package.resolved")


def in_scope(path):
    path = path.strip()
    if path in EXACT_PATHS or path.startswith(PREFIXES):
        return True
    return path.startswith(LOCKFILE_ROOTS) and path.endswith(LOCKFILE_SUFFIXES)


def read_paths(data):
    text = data.decode("utf-8", "surrogateescape")
    separator = "\0" if "\0" in text else "\n"
    return [path for path in text.split(separator) if path.strip()]


def main():
    paths = read_paths(sys.stdin.buffer.read())
    print("true" if any(in_scope(path) for path in paths) else "false")


if __name__ == "__main__":
    main()
