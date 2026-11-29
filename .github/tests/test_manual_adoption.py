"""Check names in working materials and fixed references in adoption examples."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]
AGREEMENT = ROOT / "agreements/yunxia-license"


class ManualAdoption(unittest.TestCase):
    def test_review_snapshot_includes_material_reuse_rules(self):
        policy = Path("docs/project-rights.md")
        entry = ROOT / ".yunxia-tool/tooling/yunxia.py"
        result = subprocess.check_output(
            [sys.executable, "-B", str(entry), "agreement", "--repository", str(ROOT),
             "inspect", "--id", "yunxia-license"], cwd=ROOT
        )
        snapshot = json.loads(result)["source_snapshot"]
        self.assertEqual(snapshot["dependencies"][policy.as_posix()],
                         hashlib.sha256((ROOT / policy).read_bytes()).hexdigest())

    def test_copied_declaration_separates_selected_and_reserved_material(self):
        # Fill only the block that a project would copy into its deliverable.
        # Its grant must still identify the selected material without its source table.
        templates = ("content-example.md", "CONTRIBUTION-AUTHORIZATION.md")
        for filename in templates:
            with self.subTest(template=filename):
                text = (AGREEMENT / "templates" / filename).read_text(encoding="utf-8")
                declaration = "\n".join(line[2:] for line in text.splitlines() if line.startswith("> "))
                inputs = {
                    "有权主体|授权人": "示例作者",
                    "日期": "2026-11-29",
                    "选入|选为": "示例教材第 1 版第 2 章正文",
                    "待核": "作者保留的插画、待核的封面及另行许可的附图",
                    "相应许可|各自的许可": "附图的原许可及图注",
                    "全文": "随书附录一",
                }
                if filename == "CONTRIBUTION-AUTHORIZATION.md":
                    inputs["目标项目"] = "示例教材项目的贡献记录 12"
                for prompt, value in inputs.items():
                    # Use the field's purpose, not its exact display text or position.
                    slots = [s for s in re.findall(r"［([^］]+)］", declaration) if re.search(prompt, s)]
                    self.assertEqual(len(slots), 1, (filename, prompt))
                    declaration = declaration.replace("［" + slots[0] + "］", value, 1)
                self.assertNotIn("［", declaration)
                self.assertRegex(declaration, r"仅[^。]*示例教材第 1 版第 2 章正文[^。]*《允夏许可证》")
                self.assertRegex(declaration, r"排除[^。]*作者保留的插画、待核的封面及另行许可的附图")

    def test_adjacent_fillable_fields_have_markdown_separators(self):
        raw_field = re.compile(r"^[^\s|#>*-][^：\n]{0,50}：\s*［")
        for filename in ("PROJECT-RIGHTS.md", "CONTRIBUTION-AUTHORIZATION.md", "content-example.md"):
            lines = (AGREEMENT / "templates" / filename).read_text(encoding="utf-8").splitlines()
            for n, (first, second) in enumerate(zip(lines, lines[1:]), 1):
                if raw_field.match(first) and raw_field.match(second):
                    with self.subTest(template=filename, line=n):
                        self.assertTrue(first.endswith(("  ", "\\", "<br>", "<br/>", "<br />")),
                                        "Adjacent unmarked fields render as one paragraph")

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
