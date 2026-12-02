from __future__ import annotations

from pathlib import Path
import unittest

import yaml


PROJECT_ROOT = Path(__file__).parents[2]
SKILLS_ROOT = PROJECT_ROOT / "skills"


def read_frontmatter(skill_file: Path) -> dict[str, object]:
    content = skill_file.read_text(encoding="utf-8")
    lines = content.splitlines()

    if not lines or lines[0] != "---":
        raise ValueError(f"Frontmatter mancante in {skill_file}")

    try:
        closing_marker = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError(f"Frontmatter non chiuso in {skill_file}") from exc

    metadata = yaml.safe_load("\n".join(lines[1:closing_marker]))
    if not isinstance(metadata, dict):
        raise ValueError(f"Frontmatter non valido in {skill_file}")

    return metadata


class SkillMetadataTest(unittest.TestCase):
    def test_skill_frontmatter_matches_directory_name(self) -> None:
        skill_files = sorted(SKILLS_ROOT.glob("*/SKILL.md"))

        self.assertTrue(skill_files, "Nessuna skill trovata")
        for skill_file in skill_files:
            with self.subTest(skill=skill_file.parent.name):
                metadata = read_frontmatter(skill_file)

                self.assertEqual(metadata.get("name"), skill_file.parent.name)
                self.assertIsInstance(metadata.get("description"), str)
                self.assertTrue(str(metadata["description"]).strip())


if __name__ == "__main__":
    unittest.main()
