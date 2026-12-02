from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import unittest


SCRIPT = (
    Path(__file__).parents[2]
    / "skills"
    / "project-commit-helper"
    / "scripts"
    / "build_commit_command.py"
)


class BuildCommitCommandTest(unittest.TestCase):
    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_builds_single_scope_commit(self) -> None:
        result = self.run_script(
            "--story-code",
            "PRJ-DV-001",
            "--scope",
            "BE",
            "--title",
            "Expose user profile endpoint",
            "--file",
            "api.py",
            "--entry",
            "F01T01:add the profile endpoint",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PRJ-DV-001 - [@BE] Expose user profile endpoint", result.stdout)
        self.assertIn("- [#F01T01] add the profile endpoint", result.stdout)

    def test_builds_multi_scope_commit_with_scoped_entries(self) -> None:
        result = self.run_script(
            "--story-code",
            "PRJ-DV-001",
            "--scope",
            "*",
            "--title",
            "Implement end-to-end profile update",
            "--file",
            "api.py",
            "--file",
            "form.ts",
            "--entry",
            "BE|F01T01:add the profile endpoint",
            "--entry",
            "FE|F01T02:connect the profile form",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PRJ-DV-001 - [@*] Implement end-to-end profile update", result.stdout)
        self.assertIn("- [@BE][#F01T01] add the profile endpoint", result.stdout)
        self.assertIn("- [@FE][#F01T02] connect the profile form", result.stdout)

    def test_distinguishes_generic_story_from_script_scope(self) -> None:
        result = self.run_script(
            "--story-code",
            "[*]",
            "--scope",
            "SCRIPT",
            "--title",
            "Improve deployment script",
            "--file",
            "deploy.sh",
            "--entry",
            "handle failed deployments",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[*] - [@SCRIPT] Improve deployment script", result.stdout)
        self.assertIn("- [#] handle failed deployments", result.stdout)

    def test_rejects_unscoped_entry_in_multi_scope_commit(self) -> None:
        result = self.run_script(
            "--story-code",
            "PRJ-DV-001",
            "--scope",
            "*",
            "--title",
            "Implement profile update",
            "--file",
            "api.py",
            "--entry",
            "F01T01:add the profile endpoint",
            "--entry",
            "FE|F01T02:connect the profile form",
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("every entry must declare its technical scope", result.stderr)

    def test_rejects_multi_scope_with_one_distinct_scope(self) -> None:
        result = self.run_script(
            "--story-code",
            "PRJ-DV-001",
            "--scope",
            "*",
            "--title",
            "Update backend",
            "--file",
            "api.py",
            "--entry",
            "BE|F01T01:add the profile endpoint",
            "--entry",
            "BE|F01T02:add profile validation",
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("at least two distinct entry scopes", result.stderr)

    def test_rejects_entry_scope_for_single_scope_commit(self) -> None:
        result = self.run_script(
            "--story-code",
            "PRJ-DV-001",
            "--scope",
            "BE",
            "--title",
            "Expose user profile endpoint",
            "--file",
            "api.py",
            "--entry",
            "BE|F01T01:add the profile endpoint",
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("entry scopes are allowed only", result.stderr)


if __name__ == "__main__":
    unittest.main()
