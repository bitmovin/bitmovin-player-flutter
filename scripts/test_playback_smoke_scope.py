import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parent / "playback_smoke_scope.py"


def classify(*paths):
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input="".join(f"{path}\n" for path in paths),
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


class PlaybackSmokeScopeTests(unittest.TestCase):
    def test_no_changes_are_out_of_scope(self):
        self.assertEqual(classify(), "false")

    def test_documentation_only_is_out_of_scope(self):
        self.assertEqual(classify("README.md", "CONTRIBUTING.md"), "false")

    def test_exact_paths_are_in_scope(self):
        for path in ("android/build.gradle", ".fvmrc", "example/ios/Podfile.lock", ".github/workflows/playback-smoke.yml"):
            with self.subTest(path=path):
                self.assertEqual(classify("README.md", path), "true")

    def test_player_testing_library_is_in_scope(self):
        self.assertEqual(classify("player_testing/lib/src/sources.dart"), "true")

    def test_app_lockfile_only_change_is_in_scope(self):
        for path in (
            "example/pubspec.lock",
            "example/android/gradle.lockfile",
            "example/android/app/gradle.lockfile",
            "android/buildscript-gradle.lockfile",
            "player_testing/pubspec.lock",
            "ios/bitmovin_player/Package.resolved",
        ):
            with self.subTest(path=path):
                self.assertEqual(classify(path), "true")

    def test_gradle_settings_are_in_scope(self):
        for path in ("example/android/settings.gradle", "android/gradle.properties"):
            with self.subTest(path=path):
                self.assertEqual(classify(path), "true")

    def test_non_ascii_lockfile_from_git_diff_z_is_in_scope(self):
        # Mirrors the workflow: `git diff -z --name-only` piped into the classifier.
        with tempfile.TemporaryDirectory() as repo:
            def git(*args):
                return subprocess.run(
                    ["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                    capture_output=True, check=True,
                ).stdout

            git("init", "-q")
            (Path(repo) / "README.md").write_text("base\n")
            git("add", "README.md")
            git("commit", "-q", "-m", "base")
            lockfile = Path(repo, "example", "android", "caf\u00e9", "gradle.lockfile")
            lockfile.parent.mkdir(parents=True)
            lockfile.write_text("lock\n")
            git("add", ".")
            git("commit", "-q", "-m", "lock")
            changed = git("diff", "-z", "--no-renames", "--name-only", "HEAD^1", "HEAD")
            result = subprocess.run(
                [sys.executable, str(SCRIPT)], input=changed, capture_output=True, check=True,
            )
            self.assertEqual(result.stdout.decode().strip(), "true")

    def test_root_tooling_lockfiles_are_out_of_scope(self):
        self.assertEqual(classify("package-lock.json", "Brewfile.lock.json"), "false")

    def test_similar_paths_are_out_of_scope(self):
        self.assertEqual(
            classify("player_testing/test/foo.dart", "example/android/build.gradle.kts", "docs/android/build.gradle"),
            "false",
        )


if __name__ == "__main__":
    unittest.main()
