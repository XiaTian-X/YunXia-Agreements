"""Exercise the brand-mark declaration and its stand-alone reading paths."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_adoption_delivery import PAYLOAD, ROOT, TOOL, broken_links


AGREEMENT = ROOT / "agreements/yunxia-brand-mark-display-license"
SLOTS = re.compile(r"［[^］]+］")
TEMPLATES = ("MARK-DECLARATION.md", "PROJECT-MARK-NOTICE.md")


def blank_template(filename):
    text = (AGREEMENT / "templates" / filename).read_text(encoding="utf-8")
    # Both blank forms place their optional reuse notice in a final, removable section.
    form, notice = text.rsplit("\n## ", 1)
    return re.sub(r"<!--.*?-->", "", form, flags=re.S), notice


class BrandMarkAdoption(unittest.TestCase):
    def test_fill_planned_and_effective_declarations(self):
        text, _ = blank_template("MARK-DECLARATION.md")
        match = re.search(r"^\*\*采用状态\*\*\s*［([^］]+)］$", text, re.M)
        self.assertIsNotNone(match)
        choices = match.group(1).split("／")
        self.assertEqual(len(choices), 2)
        version = "测试用固定版本 F1，全文见随附文书"
        details = {
            "标识所指对象": "虚构测试项目",
            "来源与适用的标注": "本声明 F1 附件一和附件二；署名依前表各行",
        }
        omit = {"视觉规范", "账号头像用途", "第三方共用头像", "项目身份与官方发行", "例外与其他权利人"}
        for status, opposite, date in (("拟采用", "已采用", "计划日期 2099-01-01"),
                                       ("已采用", "拟采用", "2099-01-01")):
            with self.subTest(status=status):
                selected, = [c for c in choices if c.startswith(status)]
                filled = text.replace(match.group(0), "**采用状态**　" + selected)
                rows = [
                    ("测试甲", "附件一：主版 r1", "复制图样", date, "测试绘者"),
                    ("测试乙", "附件二：共用款 r2", "指定媒体中的图样展示", date, "测试品牌"),
                ]
                lines = []
                for line in filled.splitlines():
                    if line.startswith("**许可证**"):
                        self.assertEqual(len(SLOTS.findall(line)), 1)
                        line = SLOTS.sub(version, line)
                    elif line.startswith("| ［"):
                        self.assertEqual(len(SLOTS.findall(line)), len(rows[0]))
                        for row in rows:
                            values = iter(row)
                            lines.append(SLOTS.sub(lambda _: next(values), line))
                        continue
                    elif line.startswith("|") and SLOTS.search(line):
                        label = line.split("|")[1].strip()
                        if label in omit:
                            continue  # Omit optional rows in this two-attachment fixture.
                        line = SLOTS.sub(details[label], line)
                    lines.append(line)

                result = "\n".join(lines)
                self.assertIn("**采用状态**　" + status, result)
                self.assertNotIn(opposite, result)
                self.assertNotRegex(result, r"［|］|拟授权|拟许可|拟将")
                self.assertIn(version, result)
                self.assertIn(details["来源与适用的标注"], result)
                for row in rows:
                    self.assertIn("| " + " | ".join(row) + " |", result)
                if status == "已采用":
                    self.assertRegex(selected, r"许可人.*确认.*采用")
                else:
                    self.assertIn("计划", selected)

    def test_software_grant_does_not_select_the_logo_distribution_terms(self):
        text, _ = blank_template("PROJECT-MARK-NOTICE.md")
        logo = "测试软件主图 r1"
        software = ("测试开发者", "2099-01-01", "r3 的 src/", "F2", "附件《软件许可》")
        adopted = "绘者甲的《允夏品牌标识展示许可证》固定测试版 F1，见附件一"
        upstream = "绘者甲的未编号官网声明，见附件二的固定记录"
        channel = "仅允许在指定的项目官网展示该图样"
        for label, reference, fields in (
            ("标识已适用第 7 节", adopted, (logo, adopted)),
            ("标识依其他现行依据", upstream, (logo, upstream, channel)),
        ):
            with self.subTest(mark_notice=label):
                table = {
                    "标识对应的项目": logo,
                    "项目实际使用的文件": "assets/test-logo.svg",
                    "标识使用依据": reference,
                    "来源及随附声明": "测试品牌声明附件中的主图",
                    "官方身份与发行": "测试软件官方项目网站",
                }
                options = {"软件已采用": software, "标识另有依据": (reference,), label: fields}
                lines = []
                for line in text.splitlines():
                    option = re.match(r"^- \*\*(.+?)\*\*", line)
                    if option:
                        name = option.group(1)
                        if name not in options:
                            continue  # Keep the software and mark rows chosen for this notice.
                        self.assertEqual(len(SLOTS.findall(line)), len(options[name]))
                        values = iter(options[name])
                        line = SLOTS.sub(lambda _: next(values), line)
                    elif line.startswith("|") and SLOTS.search(line):
                        line = SLOTS.sub(table[line.split("|")[1].strip()], line)
                    lines.append(line)
                result = "\n".join(lines)
                self.assertNotRegex(result, r"［|］")
                self.assertIn("软件已采用", result)
                self.assertIn("《允夏宽松许可证》F2", result)
                self.assertIn(label, result)
                self.assertIn(reference, result)
                for action in ("官方原包", "卸载", "重签"):
                    if reference == adopted:
                        self.assertIn(action, result)
                    else:
                        self.assertNotIn(action, result)
                if reference == upstream:
                    self.assertIn(channel, result)
                    self.assertNotIn("第 7 节", result)

    def test_standalone_blank_templates_identify_the_grant_before_filling(self):
        for filename in TEMPLATES:
            with self.subTest(template=filename):
                form, notice = blank_template(filename)
                trigger = next(sentence for sentence in notice.split("。") if "GitHub Release" in sentence)
                for term in ("正式版", "完整", "附件", "同时公开可取", "生效"):
                    self.assertIn(term, trigger)
                self.assertIn("https://github.com/XiaTian-X/YunXia-Agreements/releases", notice)
                self.assertIn("https://creativecommons.org/publicdomain/zero/1.0/", notice)
                self.assertRegex(notice, r"(?:无须|无需)[^。]*署名")
                self.assertNotIn("夏Xià", form)
                self.assertNotIn("CC0", form)

    def test_guide_exposes_only_the_four_fillable_passages_as_cc0(self):
        guide = (AGREEMENT / "adoption.md").read_text(encoding="utf-8")
        # Read the marked titles and copy exactly the following quoted passage, as an
        # offline recipient can do without the template files or surrounding commentary.
        passages = re.findall(r"^\*\*([^*]+)\*\*[^\n]*\bCC0\b[^\n]*\n\n> ([^\n]+)", guide, re.M)
        samples = [(title.split("（", 1)[0], text) for title, text in passages]
        expected = ("简式标识采用声明", "简式项目使用说明", "个人头像采用声明", "共用头像可选句")
        self.assertCountEqual([title for title, _ in samples], expected)
        forms = dict(samples)
        for title in expected[:3]:
            self.assertTrue(SLOTS.search(forms[title]), title)
            self.assertNotIn("夏Xià", forms[title])
        self.assertNotIn("共用款", forms["个人头像采用声明"])
        shared = forms["共用头像可选句"]
        fields = ("灰色 r2", "指定读书组", "至本次活动结束")
        self.assertEqual(len(SLOTS.findall(shared)), len(fields))
        values = iter(fields)
        filled = SLOTS.sub(lambda _: next(values), shared)
        self.assertIn("账号头像", filled)
        for value in fields:
            self.assertIn(value, filled)
        self.assertIn("https://creativecommons.org/publicdomain/zero/1.0/", guide)
        self.assertIn("https://creativecommons.org/licenses/by/4.0/", guide)

    def test_document_permission_is_outside_the_seven_mark_clauses(self):
        terms = (AGREEMENT / "LICENSE.md").read_text(encoding="utf-8")
        clauses, notice = terms.rsplit("\n## ", 1)
        self.assertEqual(re.findall(r"^## (\d+)\. ", clauses, re.M), list("1234567"))
        self.assertNotRegex(notice, r"^\d+[.、]")
        self.assertIn(AGREEMENT.name, notice)
        channel = "https://github.com/XiaTian-X/YunXia-Agreements/releases"
        self.assertIn(channel, notice)
        self.assertNotIn(channel, clauses)

    def test_reviewed_notes_map_the_formal_package_and_pinned_templates(self):
        path = AGREEMENT / "release-notes.md"
        notes = path.read_text(encoding="utf-8")
        result = subprocess.check_output(
            [sys.executable, "-B", str(TOOL / "tooling/yunxia.py"), "agreement", "--repository",
             str(ROOT), "inspect", "--id", AGREEMENT.name], cwd=ROOT,
        )
        snapshot = json.loads(result)["source_snapshot"]
        self.assertEqual(snapshot["dependencies"][path.relative_to(ROOT).as_posix()],
                         hashlib.sha256(path.read_bytes()).hexdigest())
        for filename in PAYLOAD | {"manifest.json"}:
            self.assertIn(f"`{filename}`", notes)
        mirrors = next(p for p in notes.split("\n\n") if "镜像完整正式包" in p)
        for part in ("原样", "版本说明", "审阅记录", "校验清单"):
            self.assertIn(part, mirrors)
        # Follow the package notes to the reviewed source tree. The complete
        # templates are deliberately outside the five distributed files.
        template_dir = AGREEMENT / "templates"
        source = next(p for p in notes.split("\n\n") if "source.commit" in p)
        self.assertIn(template_dir.relative_to(ROOT).as_posix(), source)
        for filename in TEMPLATES:
            template = template_dir / filename
            self.assertIn(filename, source)
            self.assertEqual(snapshot["files"][template.relative_to(AGREEMENT).as_posix()],
                             hashlib.sha256(template.read_bytes()).hexdigest())
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for filename in ("LICENSE.md", "adoption.md"):
                shutil.copyfile(AGREEMENT / filename, root / filename)
            shutil.copyfile(path, root / "notes.md")
            self.assertEqual(broken_links(root / "notes.md", root), [])

    def test_copies_resolve_without_repository_files(self):
        for names in (("LICENSE.md", "adoption.md"),
                      ("templates/MARK-DECLARATION.md",),
                      ("templates/PROJECT-MARK-NOTICE.md",)):
            with self.subTest(files=names), tempfile.TemporaryDirectory() as folder:
                root = Path(folder).resolve()
                for name in names:
                    shutil.copyfile(AGREEMENT / name, root / Path(name).name)
                for document in root.iterdir():
                    self.assertEqual(broken_links(document, root), [])
