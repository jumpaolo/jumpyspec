"""Native package metadata, canonical identity propagation, and read-only drift checks."""
from pathlib import Path
import json
import struct
import subprocess
import sys
import tempfile
import tomllib
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "scripts/sync_plugin_manifests.py"
MANIFESTS = ("plugin.json", ".claude-plugin/plugin.json", ".kimi-plugin/plugin.json", ".antigravity-plugin/plugin.json")
GROK_CATALOG = ".grok-plugin/marketplace.json"
OPENCODE_CATALOG = "skills/index.json"
CATALOGS = (".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json", GROK_CATALOG)
SKILLS = {"project-archive", "project-changelog", "project-commit-helper", "project-issue-tracker", "project-reopen",
          "project-story-delivery", "project-story-docs", "project-story-planning", "project-tech-debt"}


class PluginManifestTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.project = self.root / "source checkout with spaces"
        self.skill = self.project / "skills/project-test"
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("# Test\n", encoding="utf-8")
        source = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        version = tomllib.loads(source)["project"]["version"]
        self.fixture = source.replace(f'version = "{version}"', 'version = "1.2.3"', 1)
        (self.project / "pyproject.toml").write_text(self.fixture, encoding="utf-8")
        self.output = self.root / "staged plugin with spaces"

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", "-S", str(SCRIPT), "--project-root", str(self.project),
                               "--output-root", str(self.output), *args], cwd=self.root, capture_output=True, text=True)

    def success(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)

    def snapshot(self):
        return {p.relative_to(self.output).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.output.rglob("*") if p.is_file()}

    def write_listing(self, **changes):
        # Generate the listing from the original values for each case, independent of copy edits.
        header = "[tool.jumpyspec.listing]"
        before, _, rest = self.fixture.partition(header)
        listing = tomllib.loads(self.fixture)["tool"]["jumpyspec"]["listing"]
        listing.update(changes)
        lines = [f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in listing.items()
                 if value is not None]
        _, separator, after = rest.partition("\n[")
        source = "\n".join([before + header, *lines, ""]) + separator + after
        (self.project / "pyproject.toml").write_text(source, encoding="utf-8")

    def test_codex_listing_and_shared_svg(self):
        manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        listing = manifest["extensions"]["com.openai"]["interface"]
        self.assertEqual(listing["displayName"], "JumpySpec")
        self.assertEqual(listing["shortDescription"], "Pick up where you left off")
        source = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["jumpyspec"]["listing"]
        self.assertEqual(listing["longDescription"], source["long-description"])
        self.assertIn("\n\n", listing["longDescription"])
        self.assertEqual(listing["category"], "Productivity")
        self.assertEqual(len(listing["defaultPrompt"]), 3)
        self.assertTrue(all(p.startswith("Use JumpySpec ") for p in listing["defaultPrompt"]))
        self.assertEqual(listing["supportURL"], manifest["repository"] + "/issues")
        self.assertEqual(listing["privacyPolicyURL"], manifest["repository"] + "/blob/main/PRIVACY.md")
        self.assertTrue((ROOT / "PRIVACY.md").is_file())
        self.assertEqual(listing["logo"], listing["composerIcon"])
        icon = ROOT / listing["logo"]
        self.assertEqual(icon.resolve().parent, ROOT.resolve() / "assets")
        self.assertFalse(icon.is_symlink())
        self.assertLessEqual(icon.stat().st_size, 5 * 1024 * 1024)
        svg = ET.fromstring(icon.read_text(encoding="utf-8"))
        self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
        _, _, width, height = map(float, svg.attrib["viewBox"].split())
        self.assertEqual(width, height)
        self.assertGreaterEqual(width, 48)

    def test_claude_directory_icon(self):
        icon = ROOT / ".claude-plugin/icon.png"
        self.assertFalse(icon.is_symlink())
        self.assertLess(icon.stat().st_size, 2_000_000)
        data = icon.read_bytes()
        self.assertEqual(data[:16], b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
        width, height = struct.unpack_from(">II", data, 16)
        self.assertEqual(width, height)
        self.assertTrue(512 <= width <= 2048)
        self.assertTrue(data.endswith(bytes.fromhex("00000000 49454e44 ae426082")))

    def test_antigravity_marketplace_listing(self):
        manifest = json.loads((ROOT / ".antigravity-plugin/plugin.json").read_text(encoding="utf-8"))
        source = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["jumpyspec"]
        listing = source["listing"]
        self.assertEqual(manifest["$schema"], "https://antigravity.google/schemas/v1/plugin.json")
        self.assertEqual(manifest["displayName"], source["display-name"])
        self.assertEqual(manifest["author"]["name"], source["publisher"])
        self.assertEqual(manifest["suggestedPrompts"], listing["default-prompts"])
        self.assertEqual(manifest["keywords"], listing["keywords"])
        self.assertEqual(manifest["logo"], listing["icon"])
        logo = ET.parse(ROOT / manifest["logo"]).getroot()
        _, _, width, height = map(float, logo.attrib["viewBox"].split())
        self.assertEqual(width, height)
        self.assertGreaterEqual(width, 128)
        self.assertNotIn("skills", manifest)  # The default skills/ folder is already loaded.

    def test_grok_terminal_catalog_uses_the_portable_plugin_repository(self):
        manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        catalog = json.loads((ROOT / GROK_CATALOG).read_text(encoding="utf-8"))
        listing = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["jumpyspec"]["listing"]
        entry, = catalog["plugins"]
        self.assertEqual(catalog["owner"], manifest["author"])
        for field in ("name", "version", "description"):
            self.assertEqual(entry[field], manifest[field])
        self.assertEqual(entry["source"], {"source": "url", "url": manifest["repository"] + ".git"})
        self.assertEqual(entry["category"], listing["category"].lower())
        self.assertEqual(entry["keywords"], listing["keywords"])

    def test_opencode_catalog_includes_all_nine_skills_and_runtime_files(self):
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        entries = json.loads((ROOT / OPENCODE_CATALOG).read_text(encoding="utf-8"))["skills"]
        self.assertEqual([entry["name"] for entry in entries], sorted(SKILLS))
        for entry in entries:
            skill = ROOT / "skills" / entry["name"]
            self.assertEqual(entry["version"], project["version"])
            resources = sorted(p.relative_to(skill).as_posix() for p in skill.rglob("*")
                               if p.is_file() and p.suffix in {".md", ".py", ".json"} and p.name != "SKILL.md")
            self.assertEqual(entry["files"], ["SKILL.md", *resources], skill.name)

    def test_opencode_catalog_detects_new_resources_and_ignores_provider_files_and_caches(self):
        self.success(self.run_cli())
        before = self.snapshot()
        for name in ("agents/openai.yaml", "scripts/__pycache__/test.pyc", "scripts/.temp.py", "notes.md"):
            path = self.skill / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        self.success(self.run_cli("--check"))
        example = self.skill / "references/examples/en/demo.md"
        example.parent.mkdir(parents=True)
        example.touch()
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.strip(), f"stale {OPENCODE_CATALOG}")
        self.assertEqual(self.snapshot(), before)
        self.success(self.run_cli())
        entry, = json.loads(self.snapshot()[OPENCODE_CATALOG][0])["skills"]
        self.assertEqual(entry["files"], ["SKILL.md", "references/examples/en/demo.md"])

    def test_opencode_catalog_rejects_missing_entry_before_writing(self):
        (self.skill / "SKILL.md").unlink()
        self.assertEqual(self.run_cli().returncode, 1)
        self.assertFalse(self.output.exists())

    def test_opencode_catalog_rejects_linked_resources(self):
        (self.skill / "scripts").mkdir()
        try:
            (self.skill / "scripts/test.py").symlink_to(self.skill / "SKILL.md")
        except OSError as error:
            self.skipTest(f"Symlinks unavailable in this test environment: {error}")
        self.assertEqual(self.run_cli().returncode, 1)
        self.assertFalse(self.output.exists())

    def test_kiro_power_uses_the_portable_manifest_and_project_name_for_activation(self):
        manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["$schema"], "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
        self.assertEqual(manifest["keywords"], ["jumpyspec"])
        self.assertTrue(manifest["author"]["name"])
        self.assertEqual(manifest["license"], "MIT")
        self.assertTrue(manifest["description"].strip())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("](PRIVACY.md)", readme)
        self.assertIn(f"]({manifest['repository']}/issues)", readme)

    def test_optional_search_keywords_only_affect_antigravity_and_grok(self):
        self.success(self.run_cli())
        before = self.snapshot()
        self.write_listing(keywords=None)
        self.success(self.run_cli())
        after = self.snapshot()
        self.assertEqual({name for name in after if after[name] != before[name]},
                         {".antigravity-plugin/plugin.json", GROK_CATALOG})
        self.assertNotIn("keywords", json.loads(after[".antigravity-plugin/plugin.json"][0]))
        self.assertNotIn("keywords", json.loads(after[GROK_CATALOG][0])["plugins"][0])

    def test_shared_tagline_reaches_all_listing_descriptions(self):
        self.success(self.run_cli())
        before = self.snapshot()
        self.write_listing(tagline="Where were we?", summary="Resume your project.")
        self.success(self.run_cli())
        after = self.snapshot()
        manifest, catalog = ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"
        self.assertEqual({name for name in after if after[name] != before[name]},
                         {*MANIFESTS, catalog, GROK_CATALOG})
        portable = json.loads(after["plugin.json"][0])
        interface = portable["extensions"]["com.openai"]["interface"]
        self.assertEqual(interface["shortDescription"], "Where were we?")
        description = "Where were we? Resume your project."
        self.assertEqual(portable["description"], description)
        kimi = json.loads(after[".kimi-plugin/plugin.json"][0])
        self.assertEqual(kimi["description"], description)
        self.assertEqual(kimi["interface"]["shortDescription"], "Where were we?")
        self.assertEqual(json.loads(after[".antigravity-plugin/plugin.json"][0])["description"], description)
        self.assertEqual(json.loads(after[manifest][0])["description"], description)
        for path in (catalog, GROK_CATALOG):
            listing = json.loads(after[path][0])
            self.assertEqual(listing["description"], description)
            self.assertEqual(listing["plugins"][0]["description"], description)

    def test_summary_that_includes_the_tagline_is_used_once(self):
        summary = "Plan a project and pick up where you left off."
        self.write_listing(tagline="Pick up where you left off", summary=summary)
        self.success(self.run_cli())
        for path in (*MANIFESTS, ".claude-plugin/marketplace.json", GROK_CATALOG):
            manifest = json.loads((self.output / path).read_text(encoding="utf-8"))
            self.assertEqual(manifest["description"], summary, path)
            if "plugins" in manifest:
                self.assertEqual(manifest["plugins"][0]["description"], summary)

    def test_tagline_inside_a_word_is_still_prepended(self):
        self.write_listing(tagline="Plan", summary="Planning projects with your team.")
        self.success(self.run_cli())
        manifest = json.loads((self.output / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["description"], "Plan. Planning projects with your team.")

    def test_listing_summary_changes_only_listing_descriptions(self):
        self.success(self.run_cli())
        before = self.snapshot()
        self.write_listing(summary="Resume your project.")
        self.success(self.run_cli())
        after = self.snapshot()
        self.assertEqual({name for name in after if after[name] != before[name]},
                         {*MANIFESTS, ".claude-plugin/marketplace.json", GROK_CATALOG})
        manifest = json.loads(after[".claude-plugin/plugin.json"][0])
        self.assertEqual(manifest["description"], "Pick up where you left off. Resume your project.")
        for path in MANIFESTS:
            expected = json.loads(before[path][0])
            expected["description"] = manifest["description"]
            self.assertEqual(json.loads(after[path][0]), expected)

    def test_shared_long_description_and_prompts_at_directory_limits(self):
        self.success(self.run_cli())
        before = self.snapshot()
        copy = {"long-description": "x" * 4000, "default-prompts": ["p" * 128]}
        self.write_listing(**copy)
        self.success(self.run_cli())
        after = self.snapshot()
        self.assertEqual({name for name in after if after[name] != before[name]},
                         {"plugin.json", ".kimi-plugin/plugin.json", ".antigravity-plugin/plugin.json"})
        expected = json.loads(before[".antigravity-plugin/plugin.json"][0])
        expected["suggestedPrompts"] = copy["default-prompts"]
        self.assertEqual(json.loads(after[".antigravity-plugin/plugin.json"][0]), expected)
        expected = json.loads(before[".kimi-plugin/plugin.json"][0])
        expected["interface"]["longDescription"] = copy["long-description"]
        self.assertEqual(json.loads(after[".kimi-plugin/plugin.json"][0]), expected)
        listing = json.loads(after["plugin.json"][0])["extensions"]["com.openai"]["interface"]
        self.assertEqual(listing["longDescription"], copy["long-description"])
        self.assertEqual(listing["defaultPrompt"], copy["default-prompts"])

    def test_display_name_at_directory_limit(self):
        display = "a" * 30
        source = self.fixture.replace('display-name = "JumpySpec"', f'display-name = "{display}"')
        self.fixture = source
        self.write_listing(tagline="s" * 30)
        self.success(self.run_cli())
        manifest = json.loads((self.output / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["extensions"]["com.openai"]["interface"]["displayName"], display)
        self.assertEqual(manifest["extensions"]["com.openai"]["interface"]["shortDescription"], "s" * 30)

    def test_invalid_listing_fails_before_writing_files(self):
        cases = {
            "tagline": [None, "", "s" * 31, "two\nlines"],
            "summary": [None, " ", "First\nSecond", 42],
            "long-description": [None, " ", "x" * 4001],
            "category": [None, ""],
            "keywords": ["planning", [" "], ["Planning"], [42]],
            "default-prompts": [None, [], [" "], ["a", "b", "c", "d"], ["repeat", "repeat"],
                                ["p" * 129], ["two\nlines"], ["@example"], "one"],
            "icon": [None, "/tmp/image.svg", "./assets/../image.svg", "./assets/file.txt"],
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=str(value)[:40]):
                    self.write_listing(**{field: value})
                    result = self.run_cli()
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("error:", result.stderr)
                    self.assertFalse(self.output.exists())

    def test_repository_package_files_match_the_canonical_source_without_writes(self):
        before = {name: (ROOT / name).read_bytes() for name in (*MANIFESTS, *CATALOGS, OPENCODE_CATALOG)}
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
            if name == ".kimi-plugin/plugin.json":
                self.assertEqual(manifest["skills"], "./skills/")
                self.assertEqual(manifest["interface"]["developerName"], "sample-team")
                self.assertEqual(manifest["interface"]["websiteURL"], manifest["homepage"])
            if "repository" in manifest:
                self.assertEqual(manifest["repository"], "https://github.com/sample-team/example-framework")
            if name == "plugin.json":
                self.assertEqual(manifest["keywords"], ["example-framework"])
                listing = manifest["extensions"]["com.openai"]["interface"]
                self.assertEqual(listing["supportURL"], manifest["repository"] + "/issues")
                self.assertEqual(listing["privacyPolicyURL"], manifest["repository"] + "/blob/main/PRIVACY.md")
        entry, = json.loads(self.snapshot()[OPENCODE_CATALOG][0])["skills"]
        self.assertEqual(entry, {"name": "project-test", "version": "0.2.3", "files": ["SKILL.md"]})
        for name in CATALOGS:
            catalog = json.loads((self.output / name).read_text(encoding="utf-8"))
            self.assertEqual(catalog["name"], "example-framework")
            self.assertEqual(catalog["plugins"][0]["name"], "example-framework")
            entry = catalog["plugins"][0]
            if name == GROK_CATALOG:
                self.assertEqual(entry["version"], "0.2.3")
                self.assertEqual(entry["source"]["url"], "https://github.com/sample-team/example-framework.git")
                self.assertEqual(catalog["owner"]["name"], "sample-team")
            else:
                self.assertNotIn("version", entry)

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
        for name in (*MANIFESTS, *CATALOGS, OPENCODE_CATALOG):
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
                   ('publisher = "jumpaolo"', 'publisher = "different-owner"'),
                   ('display-name = "JumpySpec"', 'display-name = "' + "x" * 31 + '"')]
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
