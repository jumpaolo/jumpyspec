"""Native package metadata, canonical identity propagation, and read-only drift checks."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "scripts/sync_plugin_manifests.py"
MANIFESTS = ("plugin.json", ".claude-plugin/plugin.json", ".kimi-plugin/plugin.json", ".antigravity-plugin/plugin.json")
CATALOGS = (".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json")
SKILLS = {"project-archive", "project-changelog", "project-commit-helper", "project-issue-tracker", "project-reopen",
          "project-story-delivery", "project-story-docs", "project-story-planning", "project-tech-debt"}


class PluginManifestTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.project = self.root / "source checkout with spaces"
        self.project.mkdir()
        source = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        version = tomllib.loads(source)["project"]["version"]
        fixture = source.replace(f'version = "{version}"', 'version = "1.2.3"', 1)
        (self.project / "pyproject.toml").write_text(fixture, encoding="utf-8")
        self.output = self.root / "staged plugin with spaces"

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", "-S", str(SCRIPT), "--project-root", str(self.project),
                               "--output-root", str(self.output), *args], cwd=self.root, capture_output=True, text=True)

    def success(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)

    def snapshot(self):
        return {str(p.relative_to(self.output)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.output.rglob("*") if p.is_file()}

    def test_repository_package_files_match_the_canonical_source_without_writes(self):
        before = {name: (ROOT / name).read_bytes() for name in (*MANIFESTS, *CATALOGS)}
        result = subprocess.run([sys.executable, "-B", "-S", str(SCRIPT), "--check"], cwd=self.root, capture_output=True, text=True)
        self.success(result)
        self.assertEqual(before, {name: (ROOT / name).read_bytes() for name in before})

    def test_single_identity_change_propagates_to_every_native_manifest_and_catalog(self):
        path = self.project / "pyproject.toml"
        text = path.read_text(encoding="utf-8").replace('name = "jumpyspec"', 'name = "example-framework"')
        text = text.replace('version = "1.2.3"', 'version = "0.2.3"').replace('publisher = "jumpaolo"', 'publisher = "sample-team"')
        text = text.replace('github.com/jumpaolo/jumpyspec', 'github.com/sample-team/example-framework')
        path.write_text(text, encoding="utf-8")
        self.success(self.run_cli())
        for name in MANIFESTS:
            manifest = json.loads((self.output / name).read_text(encoding="utf-8"))
            self.assertEqual((manifest["name"], manifest["version"]), ("example-framework", "0.2.3"))
            self.assertEqual(manifest["homepage"], "https://github.com/sample-team/example-framework")
            if "author" in manifest:
                self.assertEqual(manifest["author"]["name"], "sample-team")
            if "repository" in manifest:
                self.assertEqual(manifest["repository"], "https://github.com/sample-team/example-framework")
        for name in CATALOGS:
            catalog = json.loads((self.output / name).read_text(encoding="utf-8"))
            self.assertEqual(catalog["name"], "example-framework")
            self.assertEqual(catalog["plugins"][0]["name"], "example-framework")
            # Catalogs defer package version to the package manifest.
            self.assertNotIn("version", catalog["plugins"][0])

    def test_missing_output_check_and_drift_detection_do_not_create_or_rewrite_files(self):
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertFalse(self.output.exists())
        self.success(self.run_cli())
        manifest = self.output / ".kimi-plugin/plugin.json"
        content = json.loads(manifest.read_text(encoding="utf-8"));content["version"] = "9.9.9"
        manifest.write_text(json.dumps(content), encoding="utf-8")
        before = self.snapshot()
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn(".kimi-plugin/plugin.json", result.stdout)
        self.assertEqual(self.snapshot(), before)
        for name in (*MANIFESTS, *CATALOGS):
            self.assertNotIn(b"\r\n", (self.output / name).read_bytes())

    def test_repeated_generation_preserves_unchanged_files_and_unrelated_work(self):
        self.success(self.run_cli())
        sentinel = self.output / "unrelated.txt";sentinel.write_text("Keep this user file.\n", encoding="utf-8")
        before = self.snapshot()
        self.success(self.run_cli())
        self.assertEqual(self.snapshot(), before)

    def test_invalid_source_metadata_fails_before_any_output_is_created(self):
        path = self.project / "pyproject.toml";original = path.read_text(encoding="utf-8")
        changes = [('version = "1.2.3"', 'version = "v1.2.3"'),
                   ('name = "jumpyspec"', 'name = "../other"'),
                   ('publisher = "jumpaolo"', 'publisher = "different-owner"')]
        for old, new in changes:
            with self.subTest(value=new):
                path.write_text(original.replace(old, new), encoding="utf-8")
                self.assertNotEqual(self.run_cli().returncode, 0)
                self.assertFalse(self.output.exists())

    def test_symlinked_output_is_rejected_before_other_outputs_are_written(self):
        outside = self.root / "outside";outside.mkdir()
        self.output.mkdir()
        try:
            (self.output / ".kimi-plugin").symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Symlinks unavailable in this test environment: {error}")
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.output / "plugin.json").exists())
        self.assertEqual(list(outside.iterdir()), [])

    def test_all_provider_manifests_expose_the_same_nine_skills_without_extra_runtime_components(self):
        actual = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
        self.assertEqual(actual, SKILLS)
        forbidden = {"mcpServers", "mcp", "apps", "hooks", "agents", "commands", "sessionStart", "systemPrompt", "systemPromptPath", "onboardingSkill"}
        def inspect(value):
            if isinstance(value, dict):
                self.assertFalse(forbidden & value.keys())
                for child in value.values(): inspect(child)
            elif isinstance(value, list):
                for child in value: inspect(child)
        for name in MANIFESTS:
            manifest = json.loads((ROOT / name).read_text(encoding="utf-8"));inspect(manifest)
            # Each host's default is skills/, except Kimi which declares it explicitly.
            skill_root = ROOT / manifest.get("skills", "./skills/")
            self.assertEqual({p.parent.name for p in skill_root.glob("*/SKILL.md")}, SKILLS)
        codex = json.loads((ROOT / CATALOGS[0]).read_text(encoding="utf-8"))
        claude = json.loads((ROOT / CATALOGS[1]).read_text(encoding="utf-8"))
        self.assertEqual((ROOT / codex["plugins"][0]["source"]["path"]).resolve(), ROOT.resolve())
        self.assertEqual((ROOT / claude["plugins"][0]["source"]).resolve(), ROOT.resolve())
        self.assertEqual(codex["plugins"][0]["policy"]["installation"], "AVAILABLE")
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
        workspace = next(p for p in lock["package"] if p.get("source") == {"virtual": "."})
        self.assertEqual((workspace["name"], workspace["version"]), (project["name"], project["version"]))


if __name__ == "__main__":
    unittest.main()
