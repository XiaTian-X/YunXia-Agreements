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


HEADINGS = dict(zip(TEMPLATES, ("标识许可采用声明", "软件与项目标识使用说明")))


def template_sections(filename):
    text = (AGREEMENT / "templates" / filename).read_text(encoding="utf-8")
    intro, body = text.split("\n## " + HEADINGS[filename] + "\n")
    form, rest = body.split("\n## 填写说明\n")
    notes, notice = rest.split("\n## 空白模板的复用\n")
    # GitHub hides HTML comments, so choices must be understandable without them.
    return form.strip(), re.sub(r"<!--.*?-->", "", intro + notes, flags=re.S), notice


def fill_row(line, fields):
    slots = SLOTS.findall(line)
    if len(fields) != len(slots):
        raise AssertionError((line, fields))
    values = iter(fields)
    return SLOTS.sub(lambda _: next(values), line)


class BrandMarkAdoption(unittest.TestCase):
    def assert_finished(self, text):
        self.assertNotRegex(text, r"［|］|<!--|填写|占位|复制“|发布前|本模板|CC0|空白模板|样稿")
        self.assertNotRegex(text, r"夏Xià|[\u4e00-\u9fff]夏 Xià|夏 Xià[\u4e00-\u9fff]")

    def test_fill_planned_and_effective_declarations(self):
        text, instructions, _ = template_sections("MARK-DECLARATION.md")
        self.assertIn("采用状态二选一", instructions)
        self.assertIn("逐行填写确切基准版和全文位置", instructions)
        match = re.search(r"^\*\*采用状态\*\*\s*［([^］]+)］$", text, re.M)
        self.assertIsNotNone(match)
        choices = match.group(1).split("／")
        self.assertEqual(len(choices), 2)
        row, = [line for line in text.splitlines() if line.startswith("| ［")]
        self.assertIn("本行确切版本及全文位置", SLOTS.findall(row)[2])
        policy = SLOTS.findall(row)[3]
        self.assertIn("固定版本", policy)
        self.assertIn("跟随后续版本", policy)
        details = {
            "标识所指对象": "虚构测试项目",
            "来源与适用的标注": "本声明附件一和附件二，署名依前表各行",
        }
        omit = {"视觉规范", "账号头像用途", "第三方共用头像", "项目身份与官方发行", "例外与其他权利人"}
        for status, opposite, date in (("拟采用", "已采用", "计划日期 2099-01-01"),
                                       ("已采用", "拟采用", "2099-01-01")):
            with self.subTest(status=status):
                selected, = [c for c in choices if c.startswith(status)]
                filled = text.replace(match.group(0), "**采用状态**　" + selected)
                # Multiple bases, including two strategies for one licensor's same image.
                rows = [
                    ("夏 Xià", "附件一：主版 r1", "F1 见附件三", "网页展示，跟随后续版本", date, "夏 Xià"),
                    ("夏 Xià", "附件一：主版 r1", "F1 见附件三", "报刊展示，固定版本", date, "夏 Xià"),
                    ("测试乙", "附件二：共用款 r2", "F2 见附件四", "指定媒体中的图样展示，跟随后续版本", date, "测试品牌"),
                ]
                lines = []
                for line in filled.splitlines():
                    if line.startswith("| ［"):
                        lines.extend(fill_row(line, fields) for fields in rows)
                        continue
                    if line.startswith("|") and SLOTS.search(line):
                        label = line.split("|")[1].strip()
                        if label in omit:
                            continue
                        line = fill_row(line, (details[label],))
                    lines.append(line)

                result = "\n".join(lines)
                self.assert_finished(result)
                self.assertIn("**采用状态**　" + status, result)
                self.assertNotIn(opposite, result)
                self.assertNotRegex(result, r"拟授权|拟许可|拟将")
                self.assertIn(details["来源与适用的标注"], result)
                self.assertRegex(result, r"未明示[^。]*仅[^。]*固定版本")
                self.assertRegex(result, r"该行许可人[^。]*跟随后续版本[^。]*基准正式版[^。]*完整")
                self.assertIn("分行列出不同用途或策略，不使同一项许可变成多项独立授权", result)
                for values in rows:
                    self.assertIn("| " + " | ".join(values) + " |", result)
                if status == "已采用":
                    self.assertRegex(selected, r"许可人.*确认.*采用")
                    self.assertNotIn("计划", result)
                else:
                    self.assertIn("仅为计划", result)
                    self.assertIn("尚未据此授权", result)
                    self.assertNotIn("已于所列实际日期", result)

    def test_switching_edition_preserves_existing_cure_deadline_and_scope(self):
        terms = (AGREEMENT / "LICENSE.md").read_text(encoding="utf-8")
        section = terms.split("\n## 6. ", 1)[1].split("\n## 7. ", 1)[0]
        self.assertIn("选版不改变原声明中图样授权的生效时间、地域或期限", section)
        self.assertIn("不重新起算已开始的补正期，也不恢复已终止的许可", section)
        self.assertIn("补正事项按问题发生时适用的版本处理，包括通知、补正期的起算、期限、届满及逾期后果", section)
        self.assertIn("单纯换版不构成补正", section)
        self.assertIn("分行列出用途或版本策略，不使同一项许可变成多项独立授权", section)
        guide = (AGREEMENT / "adoption.md").read_text(encoding="utf-8")
        days = re.search(r"共 (\d+) 个自然日", section)[1]
        self.assertIn(f"假设后续版将期限延长到 60 天，在补正期第 20 天换版，原问题仍须在原定的 {days} 天内", guide)
        self.assertRegex(guide, r"网页漏标逾期未补正[^。]+同一项许可[^。]+头像使用也受影响")

    def test_software_grant_does_not_select_the_logo_distribution_terms(self):
        text, instructions, _ = template_sections("PROJECT-MARK-NOTICE.md")
        self.assertIn("拟采用不产生授权", instructions)
        self.assertIn("每组图样只保留", instructions)
        self.assertRegex(instructions, r"有效授权覆盖图样及所选版本[^。]*第 7 节")
        self.assertRegex(instructions, r"只有其他上游声明[^。]*标识依其他现行依据")
        logo = "测试软件主图 r1"
        grant, = [line for line in text.splitlines() if line.startswith("- **软件已采用**")]
        self.assertIn("跟随后续版本", SLOTS.findall(grant)[3])
        software = ("夏 Xià", "2099-01-01", "r3 的 src/", "F2（本行范围以 F2 为基准，跟随后续版本）", "附件《软件许可》")
        adopted = "绘者甲的《允夏品牌标识展示许可证》固定测试版 F1，见附件一"
        upstream = "绘者甲的未编号官网声明，见附件二的固定记录"
        channel = "仅允许在指定的项目官网展示该图样"
        transfer = ("测试软件", "2.4.0", "官方发布清单第 9 号", "夏 Xià")
        for label, reference, fields in (
            ("标识已适用第 7 节", adopted, (logo, adopted)),
            ("标识依其他现行依据", upstream, (logo, upstream, channel)),
        ):
            with self.subTest(mark_notice=label):
                table = {
                    "标识对应的项目": (logo,),
                    "项目实际使用的文件": ("assets/test-logo.svg",),
                    "标识使用依据": (reference,),
                    "来源及随附声明": ("测试品牌声明附件中的主图",),
                }
                if reference == adopted:
                    table["原包转发"] = transfer
                else:
                    table["官方身份与发行"] = ("测试软件官方项目网站",)
                options = {"软件已采用": software, "标识另有依据": (reference,), label: fields}
                result = self.fill_notice(text, table, options)
                self.assertIn("软件已采用", result)
                self.assertIn("许可人：夏 Xià。", result)
                self.assertNotIn("软件拟采用", result)
                self.assertIn("《允夏宽松许可证》F2", result)
                self.assertEqual(result.count("跟随后续版本"), 1)
                self.assertIn(label, result)
                self.assertIn(reference, result)
                if reference == adopted:
                    for action in ("官方原包", "卸载", "重签", "保持内容完整", "无须改动原包", "单独核验"):
                        self.assertIn(action, result)
                    self.assertIn("原项目：测试软件。软件包版本：2.4.0。可核验的官方来源：官方发布清单第 9 号。实际分发者：夏 Xià。", result)
                    self.assertNotIn("标识依其他现行依据", result)
                else:
                    for action in ("官方原包", "卸载", "重签", "原包转发", "第 7 节"):
                        self.assertNotIn(action, result)
                    self.assertIn(channel, result)

    def fill_notice(self, text, table, options):
        lines = []
        for line in text.splitlines():
            option = re.match(r"^- \*\*(.+?)\*\*", line)
            if option:
                if option[1] not in options:
                    continue
                line = fill_row(line, options[option[1]])
            elif line.startswith("|") and SLOTS.search(line):
                label = line.split("|")[1].strip()
                if label not in table:
                    continue
                line = fill_row(line, table[label])
            lines.append(line)
        result = "\n".join(lines)
        self.assert_finished(result)
        return result

    def test_planned_software_and_forwarded_artwork_are_not_new_grants(self):
        text, _, _ = template_sections("PROJECT-MARK-NOTICE.md")
        table = {
            "标识对应的项目": ("文集标识 r3",),
            "项目实际使用的文件": ("封面图标",),
            "标识使用依据": ("绘者甲的声明，见附件一",),
            "来源及随附声明": ("原稿及署名见附件二",),
        }
        options = {
            "软件拟采用": ("夏 Xià", "文集源码 r3", "F1（固定版本）"),
            "仅转交已有标识": ("绘者甲", "文集标识 r3", "附件一", "附件二"),
            "标识依其他现行依据": ("文集标识 r3", "附件一", "随本电子书展示"),
        }
        result = self.fill_notice(text, table, options)
        self.assertIn("拟许可人：夏 Xià。", result)
        self.assertIn("原许可人：绘者甲。", result)
        self.assertIn("随本电子书展示", result)
        self.assertNotRegex(result, r"软件已采用|已按|第 7 节|原包转发|官方原包")

    def test_standalone_blank_templates_identify_the_grant_before_filling(self):
        for filename in TEMPLATES:
            with self.subTest(template=filename):
                form, instructions, notice = template_sections(filename)
                self.assertIn("发布前", instructions)
                self.assertIn("交付", instructions)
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
        self.assertEqual(snapshot["dependencies"]["docs/principles.md"],
                         hashlib.sha256((ROOT / "docs/principles.md").read_bytes()).hexdigest())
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
