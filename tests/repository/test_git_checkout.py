"""Check the plugin as a Git clone delivers it: tracked files only, no development tools."""
from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


REPOSITORY = Path(__file__).parents[2]
# Built from parts so this file does not match its own scan.
PRIVATE_REFERENCES = re.compile("|".join((
    r"/" + r"Users/", r"[A-Za-z]:\\" + r"Users\\", r"/" + r"home/[a-z]",
    "jumpyspec" + "-internal", "ai" + "-skills", "JPL" + "-SPEC",
    r"[\w.+-]+@(?!example\.(?:com|org|net)\b)[\w-]+\.[a-z]{2,}",
)))


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPOSITORY, check=True, capture_output=True,
                          text=True, encoding="utf-8").stdout


def tracked_checkout() -> bool:
    if shutil.which("git") is None:
        return False
    result = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=REPOSITORY,
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode == 0 and Path(result.stdout.strip()).resolve() == REPOSITORY.resolve()


@unittest.skipUnless(tracked_checkout(), "requires a Git checkout of this repository")
class GitCheckoutTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.clone = Path(temporary.name) / "clone with spaces"
        self.working = Path(temporary.name) / "unrelated working directory"
        self.working.mkdir()
        self.files = [name for name in git("ls-files", "-z", "--cached").split("\0")
                      if name and (REPOSITORY / name).is_file()]
        for name in self.files:
            target = self.clone / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPOSITORY / name, target)

    def run_isolated(self, script: Path, *args: str) -> subprocess.CompletedProcess[str]:
        # -E and -s ignore PYTHON* variables and user site-packages; the script
        # directory stays importable, as when a user runs the helper directly.
        return subprocess.run([sys.executable, "-E", "-s", "-B", str(script), *args], cwd=self.working,
                              capture_output=True, text=True, encoding="utf-8")

    def test_tracked_content_is_portable(self) -> None:
        links = [line.split("\t", 1)[1] for line in git("ls-files", "-s").splitlines()
                 if line.startswith("120000 ")]
        self.assertEqual(links, [], "symbolic links do not survive native Windows checkouts")
        for name in self.files:
            data = (REPOSITORY / name).read_bytes()
            with self.subTest(file=name):
                if name == ".claude-plugin/icon.png":
                    # The directory icon is binary. Its PNG signature includes CRLF.
                    self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
                    continue
                self.assertNotIn(b"\r\n", data, "checkout must keep LF endings (.gitattributes)")
                text = data.decode("utf-8")
                self.assertIsNone(PRIVATE_REFERENCES.search(text), "private reference in distributed file")

    def test_generated_files_are_in_sync_in_the_clone(self) -> None:
        for script in ("sync_plugin_manifests.py", "sync_document_contract.py"):
            with self.subTest(script=script):
                result = self.run_isolated(self.clone / "scripts" / script, "--check")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_skill_scripts_run_from_the_clone_with_the_standard_library_only(self) -> None:
        skills = sorted(p.parent for p in (self.clone / "skills").glob("*/SKILL.md"))
        self.assertEqual(len(skills), 9)
        for script in sorted(self.clone.glob("skills/*/scripts/**/*.py")):
            if '__name__ == "__main__"' not in script.read_text(encoding="utf-8"):
                continue
            with self.subTest(script=str(script.relative_to(self.clone))):
                result = self.run_isolated(script, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout.lower())

    def test_document_author_defaults_and_explicit_attribution(self) -> None:
        for author, author_args in (("JumpySpec", ()), ("Demo Agent", ("--author", "Demo Agent"))):
            with self.subTest(author=author):
                project = self.working / author
                docs = project / "_docs/APP-DEMO"
                proposal = self.working / "proposal.json"
                proposal.write_text(json.dumps([{
                    "story": "APP-DEMO-001",
                    "next_delivery": "Implement catalogue search",
                    "conditions": "-",
                }]), encoding="utf-8")
                commands = (
                    ("project-story-docs", "scaffold_story_docs.py", "APP-DEMO-001",
                     "--title", "Catalogue search", "--with-design"),
                    ("project-story-planning", "update_planning.py", "APP-DEMO"),
                    ("project-story-planning", "manage_execution_plan.py", "APP-DEMO",
                     "--mode", "create", "--proposal", str(proposal), "--updated-by", "Demo Operator"),
                    ("project-issue-tracker", "scaffold_issues.py", "APP-DEMO",
                     "--add", "--title", "Example issue", "--area", "Catalogue"),
                    ("project-tech-debt", "scaffold_tech_debt.py", "APP-DEMO",
                     "--add", "--description", "Example debt", "--area", "Catalogue"),
                )
                for skill, script, *args in commands:
                    result = self.run_isolated(self.clone / "skills" / skill / "scripts" / script,
                                               *args, "--project-root", str(project), *author_args)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

                documents = sorted(docs.rglob("*.md"))
                self.assertEqual(len(documents), 12)
                for document in documents:
                    with self.subTest(document=document.relative_to(docs)):
                        self.assertIn(f"\nauthor: {author}\n", document.read_text(encoding="utf-8"))

    def test_story_helpers_write_lf_documents_from_the_clone(self) -> None:
        project = self.working / "project"
        scaffold = self.clone / "skills/project-story-docs/scripts/scaffold_story_docs.py"
        status = self.clone / "skills/project-story-delivery/scripts/update_tasklist_status.py"
        result = self.run_isolated(scaffold, "APP-DEMO-001", "--project-root", str(project), "--language", "en")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        story = project / "_docs/APP-DEMO/APP-DEMO-001"
        tasklist = story / "02_tasklist.md"
        self.assertIn("| [ ] | F01T01 |", tasklist.read_text(encoding="utf-8"))
        result = self.run_isolated(status, str(tasklist), "F01T01", "--status", "in_progress")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("| [~] | F01T01 |", tasklist.read_text(encoding="utf-8"))
        documents = sorted(story.glob("*.md"))
        self.assertTrue(documents)
        for document in documents:
            with self.subTest(document=document.name):
                self.assertNotIn(b"\r\n", document.read_bytes())
        self.assertFalse((self.clone / "_docs").exists())


if __name__ == "__main__":
    unittest.main()
