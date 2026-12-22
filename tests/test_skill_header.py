"""The skill loads in every agent."""
import pathlib
import re
import unittest


class SkillHeader(unittest.TestCase):
    def test_description_fits_every_agent(self):
        """Over 1,024 characters Copilot CLI drops the skill and Codex cuts the text; an unquoted colon is not valid YAML."""
        text = (pathlib.Path(__file__).resolve().parents[1] / "skills" / "mapwright" / "SKILL.md").read_text(encoding="utf-8")
        found = re.search(r'(?m)^description: "([^"]+)"$', text.split("\n---", 1)[0])
        self.assertIsNotNone(found, "the description is one quoted line")
        self.assertLessEqual(len(found.group(1).encode("utf-16-le")) // 2, 1024)


if __name__ == "__main__":
    unittest.main()
