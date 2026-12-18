"""Tests for scripts/validate_skills.py: each check must catch the mistake it exists for."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "validate_skills.py"
spec = importlib.util.spec_from_file_location("validate_skills", SCRIPT)
validator = importlib.util.module_from_spec(spec)
sys.modules["validate_skills"] = validator
spec.loader.exec_module(validator)

GOOD = """---
name: demo-skill
description: Does a thing. Use when the user asks for the thing.
license: MIT
metadata:
  category: craft
  version: "9.9.9"
---

# Demo

Body text.
"""


class ValidatorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.saved = (validator.ROOT, validator.SKILLS)
        validator.ROOT, validator.SKILLS = self.root, self.root / "skills"
        validator.errors.clear()
        validator.warnings.clear()
        self.addCleanup(self.restore)

    def restore(self) -> None:
        validator.ROOT, validator.SKILLS = self.saved
        validator.errors.clear()
        validator.warnings.clear()

    def skill(self, text: str = GOOD, name: str = "demo-skill", files: dict | None = None) -> Path:
        folder = self.root / "skills" / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(text, encoding="utf-8")
        for rel, content in (files or {}).items():
            path = folder / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return folder

    def check(self, folder: Path, names: set | None = None) -> list:
        validator.check_skill(folder, "9.9.9", names or {folder.name})
        return list(validator.errors)

    def test_valid_skill_has_no_errors_or_warnings(self) -> None:
        self.assertEqual(self.check(self.skill()), [])
        self.assertEqual(validator.warnings, [])

    def test_field_outside_the_specification_is_an_error(self) -> None:
        text = GOOD.replace("license: MIT\n", "license: MIT\ncontext: fork\n")
        errors = self.check(self.skill(text))
        self.assertEqual(len(errors), 1)
        self.assertIn("'context' is not in the Agent Skills specification", errors[0])

    def test_compatibility_is_allowed(self) -> None:
        text = GOOD.replace("license: MIT\n", "license: MIT\ncompatibility: Requires gh and network access.\n")
        self.assertEqual(self.check(self.skill(text)), [])

    def test_compatibility_over_500_characters_is_an_error(self) -> None:
        text = GOOD.replace("license: MIT\n", "license: MIT\ncompatibility: " + "x" * 501 + "\n")
        errors = self.check(self.skill(text))
        self.assertTrue(any("compatibility must be 1 to 500" in e for e in errors), errors)

    def test_name_must_match_folder_and_pattern(self) -> None:
        errors = self.check(self.skill(GOOD.replace("demo-skill", "demo--skill")))
        self.assertTrue(any("must equal the folder name" in e for e in errors), errors)
        self.assertTrue(any("lowercase words joined by hyphens" in e for e in errors), errors)

    def test_unquoted_colon_space_in_description_is_rejected(self) -> None:
        text = GOOD.replace("Does a thing.", "Does a thing: carefully.")
        errors = self.check(self.skill(text))
        self.assertTrue(any("breaks strict YAML parsers" in e for e in errors), errors)

    def test_description_over_1024_characters_is_an_error(self) -> None:
        text = GOOD.replace("Does a thing.", "Does a thing. " + "x" * 1024)
        errors = self.check(self.skill(text))
        self.assertTrue(any("the limit is 1024" in e for e in errors), errors)

    def test_version_must_equal_the_plugin_version(self) -> None:
        errors = self.check(self.skill(GOOD.replace("9.9.9", "1.0.0")))
        self.assertTrue(any("differs from the plugin version" in e for e in errors), errors)

    def test_cross_reference_to_a_missing_skill_is_an_error(self) -> None:
        folder = self.skill(GOOD + "\nFor more, see `no-such-skill`. Also see `real-skill`.\n")
        errors = self.check(folder, names={"demo-skill", "real-skill"})
        self.assertEqual(len(errors), 1)
        self.assertIn("`no-such-skill`", errors[0])

    def test_broken_link_in_skill_and_in_reference_file(self) -> None:
        text = GOOD + "\nRead [the guide](references/guide.md) and [gone](references/gone.md).\n"
        folder = self.skill(text, files={"references/guide.md": "See [missing](missing.md).\n"})
        errors = self.check(folder)
        self.assertTrue(any("SKILL.md: broken relative link: references/gone.md" in e for e in errors), errors)
        self.assertTrue(any("references/guide.md: broken relative link: missing.md" in e for e in errors), errors)

    def test_link_that_leaves_the_skill_folder_is_an_error(self) -> None:
        (self.root / "README.md").write_text("readme\n", encoding="utf-8")
        errors = self.check(self.skill(GOOD + "\nSee [the readme](../../README.md).\n"))
        self.assertTrue(any("link leaves the skill folder" in e for e in errors), errors)

    def test_bundled_file_nobody_mentions_is_an_error(self) -> None:
        folder = self.skill(files={"scripts/helper.py": "print('hi')\n", "scripts/__pycache__/x.pyc": ""})
        errors = self.check(folder)
        self.assertEqual(len(errors), 1)
        self.assertIn("bundled file scripts/helper.py is never mentioned", errors[0])

    def test_oversized_body_is_a_warning(self) -> None:
        self.assertEqual(self.check(self.skill(GOOD + "word " * 5000)), [])
        self.assertTrue(any("the spec recommends under 5000" in w for w in validator.warnings), validator.warnings)

    def test_skill_counts_in_docs_must_match(self) -> None:
        (self.root / "README.md").write_text("**3 [Agent Skills](x)** and all 4 skills, 4 skill(s).\n", encoding="utf-8")
        validator.check_counts(4)
        self.assertEqual(validator.errors, ["README.md: says 3 skills, but there are 4"])


class RepositoryTest(unittest.TestCase):
    def test_this_repository_passes(self) -> None:
        validator.errors.clear()
        validator.warnings.clear()
        self.assertEqual(validator.main(), 0, validator.errors)
        self.assertEqual(validator.warnings, [])
        validator.errors.clear()


if __name__ == "__main__":
    unittest.main()
