"""A recipient can resolve the license reference in each specimen declaration."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[2]
AGREEMENT = ROOT / "agreements/yunxia-license"


class ManualAdoption(unittest.TestCase):
    def test_declarations_identify_the_fixed_text_in_the_registry(self):
        base = json.loads((AGREEMENT / "agreement.json").read_bytes())["base"]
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
                aid, version, digest = (base[k] for k in ("agreement_id", "version", "sha256"))
                for field in (aid, version, digest):
                    self.assertRegex(declaration, r"(?<![a-zA-Z0-9_.-])" + re.escape(field) + r"(?![a-zA-Z0-9_.-])")
                entry = json.loads((ROOT / "registry" / aid / (version + ".json")).read_bytes())
                source = entry["source"]
                payload = subprocess.check_output(
                    ["git", "show", source["commit"] + ":" + source["files"]["text.txt"]], cwd=ROOT
                )
                self.assertEqual(digest, hashlib.sha256(payload).hexdigest())
