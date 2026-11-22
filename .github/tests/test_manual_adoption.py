"""Check names in working materials and fixed references in adoption examples."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[2]
AGREEMENT = ROOT / "agreements/yunxia-license"


class ManualAdoption(unittest.TestCase):
    def test_working_text_and_guide_identify_current_license(self):
        metadata = json.loads((AGREEMENT / "agreement.json").read_bytes())
        names = metadata["name"].split(" / ")
        self.assertFalse((AGREEMENT / "text.txt").exists())
        self.assertFalse((AGREEMENT / "LICENSE.txt").exists())
        title = (AGREEMENT / "LICENSE.md").read_text(encoding="utf-8").splitlines()[0]
        for name in names:
            self.assertIn(name, title)
        guide_heading = (AGREEMENT / "adoption.md").read_text(encoding="utf-8").splitlines()[0]
        self.assertIn(names[0], guide_heading)

    def test_declarations_identify_the_fixed_text_in_the_registry(self):
        base = json.loads((AGREEMENT / "agreement.json").read_bytes())["base"]
        aid, version, digest = (base[k] for k in ("agreement_id", "version", "sha256"))
        entry = json.loads((ROOT / "registry" / aid / (version + ".json")).read_bytes())
        source = entry["source"]
        names = {"LICENSE.md", "LICENSE.txt", "text.txt"}.intersection(source["files"])
        self.assertEqual(len(names), 1)
        body_name, = names
        payload = subprocess.check_output(
            ["git", "show", source["commit"] + ":" + source["files"][body_name]], cwd=ROOT
        )
        self.assertEqual(digest, hashlib.sha256(payload).hexdigest())
        fixed_name = entry["display_name"].split(" / ", 1)[0]
        self.assertIn(fixed_name, payload.decode("utf-8").splitlines()[0])
        templates = {
            "PROJECT-RIGHTS.md": "拟采用声明：",
            "CONTRIBUTION-AUTHORIZATION.md": "> ",
            "content-example.md": "> ",
            "LICENSE-OPTIONS.md": "| A |",
        }
        for filename, start in templates.items():
            with self.subTest(template=filename):
                lines = (AGREEMENT / "templates" / filename).read_text(encoding="utf-8").splitlines()
                declaration = "\n".join(line for line in lines if line.startswith(start))
                self.assertIn(fixed_name, declaration)
                for field in (aid, version, digest):
                    self.assertRegex(declaration, r"(?<![a-zA-Z0-9_.-])" + re.escape(field) + r"(?![a-zA-Z0-9_.-])")
