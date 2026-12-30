"""Keep docs/first-story.md truthful by replaying its helper-only route."""
from __future__ import annotations

from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).parents[2]
GUIDE = ROOT / "docs/first-story.md"
TASKLIST = "$PROJECT/_docs/APP-DEMO/APP-DEMO-001/02_tasklist.md"
OBJECTIVE = "Add case-insensitive text search to the sample product catalogue."
TASK_ROWS = (
    "| [ ] | F01T01 | Implement the catalogue search function. | - | - |\n"
    "| [ ] | F01T02 | Add tests for empty and mixed-case queries. | F01T01 | - |"
)
SCAFFOLD = ("project-story-docs", "story_docs.py")
PLANNING = ("project-story-planning", "update_planning.py")
STATUS = ("project-story-delivery", "update_tasklist_status.py")


def guide_command(script: tuple[str, str], *args: str) -> str:
    skill, name = script
    return " ".join([f'python3 "$JUMPYSPEC/skills/{skill}/scripts/{name}"', *args])


def github_anchor(heading: str) -> str:
    text = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return text.replace(" ", "-")


class FirstStoryWalkthroughTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.plugin = self.root / "jumpyspec clone"
        shutil.copytree(ROOT / "skills", self.plugin / "skills",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        self.project = self.root / "catalogue-demo"
        self.project.mkdir()
        self.cwd = self.root / "unrelated directory"
        self.cwd.mkdir()
        self.guide = GUIDE.read_text(encoding="utf-8")

    def run_guide(self, script: tuple[str, str], *args: str) -> subprocess.CompletedProcess[str]:
        """Run a command line exactly as written in the guide, as a POSIX shell would split it."""
        line = guide_command(script, *args)
        self.assertIn(line, self.guide)
        line = line.replace("$JUMPYSPEC", str(self.plugin)).replace("$PROJECT", str(self.project))
        program, *argv = shlex.split(line)
        self.assertEqual(program, "python3")
        return subprocess.run([sys.executable, "-B", "-S", *argv],
                              cwd=self.cwd, check=False, capture_output=True, text=True)

    def run_script(self, script: tuple[str, str], *args: str) -> subprocess.CompletedProcess[str]:
        skill, name = script
        return subprocess.run(
            [sys.executable, "-B", "-S", str(self.plugin / "skills" / skill / "scripts" / name), *args],
            cwd=self.cwd, check=False, capture_output=True, text=True,
        )

    def assert_success(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, result.stderr)

    def story_row(self) -> str:
        planning = (self.project / "_docs/APP-DEMO/planning.md").read_text(encoding="utf-8")
        rows = [line for line in planning.splitlines() if "| APP-DEMO-001 |" in line]
        self.assertEqual(len(rows), 1, planning)
        return rows[0]

    def plugin_files(self) -> dict[str, bytes]:
        return {str(p.relative_to(self.plugin)): p.read_bytes()
                for p in self.plugin.rglob("*") if p.is_file()}

    def test_helper_route_creates_starts_and_resumes_the_story(self) -> None:
        plugin_before = self.plugin_files()
        story = self.project / "_docs/APP-DEMO/APP-DEMO-001"

        self.assert_success(self.run_guide(SCAFFOLD, "scaffold", "APP-DEMO-001", '--project-root "$PROJECT"', "--language en"))
        names = {p.name for p in story.iterdir()}
        self.assertEqual(names, {"00_overview.md", "01_analysis.md", "02_tasklist.md", "03_decision.md", "README.md"})

        # The manual edits the guide asks for: objective prose and the two task rows.
        overview = story / "00_overview.md"
        text = overview.read_text(encoding="utf-8")
        self.assertIn("Describe the expected outcome.", text)
        overview.write_text(text.replace("Describe the expected outcome.", OBJECTIVE, 1), encoding="utf-8")
        tasklist = story / "02_tasklist.md"
        text = tasklist.read_text(encoding="utf-8")
        placeholder = "| [ ] | F01T01 | To be defined | - | - |"
        self.assertIn(placeholder, text)
        self.assertIn(TASK_ROWS, self.guide)
        tasklist.write_text(text.replace(placeholder, TASK_ROWS, 1), encoding="utf-8")

        planning = (PLANNING, "APP-DEMO", '--project-root "$PROJECT"')
        self.assert_success(self.run_guide(*planning, "--language en"))
        registered = self.story_row()
        self.assertEqual(registered, f"| [ ] | APP-DEMO-001 | {OBJECTIVE} | - |")
        self.assertIn(registered, self.guide)

        self.assert_success(self.run_guide(STATUS, f'"{TASKLIST}"', "F01T01", "--status in_progress"))
        self.assert_success(self.run_guide(*planning))
        self.assertTrue(self.story_row().startswith("| [~] | APP-DEMO-001 |"))

        for task in ("F01T01", "F01T02"):
            self.assert_success(self.run_guide(STATUS, f'"{TASKLIST}"', task, "--status done"))
        planning_file = self.project / "_docs/APP-DEMO/planning.md"
        before_check = planning_file.read_bytes()
        check = self.run_guide(*planning, "--check")
        self.assertEqual(check.returncode, 1, check.stderr)
        self.assertIn("changes required", check.stdout + check.stderr)
        self.assertEqual(planning_file.read_bytes(), before_check)

        self.assert_success(self.run_guide(*planning))
        self.assertEqual(self.story_row(), f"| [x] | APP-DEMO-001 | {OBJECTIVE} | - |")
        self.assertEqual(self.plugin_files(), plugin_before)
        self.assertFalse((self.plugin / "_docs").exists())

    def test_diagnosis_messages_match_the_scripts(self) -> None:
        cases = (
            (SCAFFOLD, ("scaffold", "app-demo-1", "--project-root", str(self.project), "--language", "en"),
             "error: Invalid story code. Expected the project code, a hyphen and 3 or 4 digits, for example APP-DEMO-001."),
            (SCAFFOLD, ("scaffold", "APP-DEMO-001", "--project-root", str(self.project), "--language", "IT"),
             "Invalid language code 'IT': use an ISO 639-1 code of two lowercase letters, such as en or it"),
        )
        for script, args, message in cases:
            with self.subTest(message=message):
                result = self.run_script(script, *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertIn(f"`{message}`", self.guide)
        self.assertFalse((self.project / "_docs").exists())

        scaffold = ("scaffold", "APP-DEMO-001", "--project-root", str(self.project), "--language", "en")
        self.assert_success(self.run_script(SCAFFOLD, *scaffold))
        rerun = self.run_script(SCAFFOLD, *scaffold)
        self.assert_success(rerun)
        self.assertRegex(rerun.stdout, r"(?m)^skip\s")
        self.assertIn("`skip` lines", self.guide)

        tasklist = self.project / "_docs/APP-DEMO/APP-DEMO-001/02_tasklist.md"
        missing = self.run_script(STATUS, str(tasklist), "F01T03", "--status", "done")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("error: task F01T03 not found in ", missing.stderr)
        self.assertIn("`error: task F01T03 not found in ...`", self.guide)

    def test_guide_links_and_anchors_resolve(self) -> None:
        links = re.findall(r"\]\(([^)\s]+)\)", self.guide)
        self.assertTrue(links)
        for link in links:
            if link.startswith(("http://", "https://")):
                continue
            with self.subTest(link=link):
                path, _, anchor = link.partition("#")
                target = (GUIDE.parent / path).resolve() if path else GUIDE
                self.assertTrue(target.is_file(), target)
                if anchor:
                    headings = re.findall(r"(?m)^#{1,6} (.+)$", target.read_text(encoding="utf-8"))
                    self.assertIn(anchor, {github_anchor(h) for h in headings})


if __name__ == "__main__":
    unittest.main()
