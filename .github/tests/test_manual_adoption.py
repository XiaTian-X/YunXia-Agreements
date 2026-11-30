"""Check the fixed references and forms used for manual adoption."""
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
    def test_self_license_notices_identify_the_selected_stage(self):
        policy = (ROOT / "docs/project-rights.md").read_text(encoding="utf-8")
        # The two stages can have identical text. The grant needs to identify
        # which stage applies and where the specified candidate can be found.
        for role in ("正文文书", "模板"):
            with self.subTest(role=role):
                notice = next(line for line in policy.splitlines() if line.startswith("- " + role + "："))
                self.assertRegex(notice, r"［[^］]*版本身份[^］]*］")
                self.assertRegex(notice, r"［[^］]*确认记录[^］]*］")
        choices = dict(re.findall(r"^\| (仅候选版|仅首次正式版|两者均适用) \| (.+?) \|$", policy, re.M))
        self.assertEqual(set(choices), {"仅候选版", "仅首次正式版", "两者均适用"})
        self.assertNotIn("正式版", choices["仅候选版"])
        self.assertRegex(choices["仅候选版"], r"仅[^。]*候选版")
        self.assertRegex(choices["仅首次正式版"], r"仅[^。]*由[^。]*候选版[^。]*首次正式版")
        self.assertRegex(choices["两者均适用"], r"适用[^。]*候选版[^。]*首次正式版")

    def test_confirming_facts_leaves_pending_permissions_open(self):
        policy = (ROOT / "docs/project-rights.md").read_text(encoding="utf-8")
        # The signer confirms the creation history and channel while the rights
        # to an excerpt remain unresolved. No grant for that excerpt follows.
        rule = next((p for p in policy.split("\n\n") if "待核项" in p and "渠道" in p), "")
        self.assertRegex(rule, r"只确认[^。]*事实")
        self.assertRegex(rule, r"已核实[^。]*范围[^。]*许可[^。]*生效")
        self.assertRegex(rule, r"待核项[^。]*另行确认")

    def test_final_guide_examples_and_notes_have_traceable_grants(self):
        policy = (ROOT / "docs/project-rights.md").read_text(encoding="utf-8")
        # Follow the notice for each deliverable after attribution has changed
        # the guide, or the permission summary has changed the package notes.
        notices = dict(re.findall(r"^- ([^：]+)：(.+)$", policy, re.M))
        for label, grant in (("指南", "CC BY 4.0"), ("指南示例", "CC0 1.0"),
                             ("版本说明", "notes.md")):
            with self.subTest(material=label):
                notice = notices.get(label, "")
                self.assertIn("首次正式版公开", notice)
                self.assertIn(grant, notice)
        final = next((p for p in policy.split("\n\n") if "四段示例" in p and "摘要" in p), "")
        for scope in ("正文", "模板", "指南", "版本说明"):
            self.assertIn(scope, final)
        self.assertRegex(final, r"改后[^。]*摘要[^。]*确认")
        self.assertRegex(policy, r"更换候选[^。]*摘要相同[^。]*另行确认")

    def test_first_push_and_later_complete_mirror_are_separate_scopes(self):
        policy = (ROOT / "docs/project-rights.md").read_text(encoding="utf-8")
        first_push = next((p for p in policy.split("\n\n") if "推送前" in p), "")
        self.assertIn("提前公开许可", first_push)
        for exposed in ("release-notes.md", "登记", "提交历史", "标签"):
            self.assertIn(exposed, first_push)
        mirror = next((p for p in policy.split("\n\n") if "运营者" in p and "镜像" in p), "")
        self.assertIn("版本", mirror)
        self.assertRegex(mirror, r"完整正式包[^。]*分发依据[^。]*notes\.md")

    def test_copied_formal_only_notices_start_when_the_complete_release_is_public(self):
        lines = (ROOT / "docs/project-rights.md").read_text(encoding="utf-8").splitlines()
        formal_only = next(line.split("|")[2].strip() for line in lines if line.startswith("| 仅首次正式版 |"))
        for material in ("正文文书", "模板"):
            with self.subTest(material=material):
                notice = next(line for line in lines if line.startswith("- " + material + "："))
                # A reader can have this notice from a public tag before the ZIP is public.
                notice, fields_filled = re.subn(r"［[^］]*版本身份[^］]*］", formal_only, notice)
                self.assertEqual(fields_filled, 1)
                trigger = next((s for s in notice.split("。") if "首次公开可取" in s), "")
                for condition in ("指定 GitHub Release", "候选", "相符", "完整", "附件", "生效"):
                    self.assertIn(condition, trigger)

    def test_release_notes_notice_matches_each_github_copy_and_its_timing(self):
        policy = (ROOT / "docs/project-rights.md").read_text(encoding="utf-8")
        notice = next(line for line in policy.splitlines() if line.startswith("- 版本说明："))
        phases = (
            ("获准准备", ("全文", "Release 草稿", "notes.md", "ZIP", "上传")),
            ("首次正式版公开", ("Release 页面", "展示全文", "notes.md", "随正式包")),
            ("登记回执后", ("原样", "latest/notes.md", "推送", "单独")),
            ("提前公开", ("原件", "登记", "历史", "确认记录")),
        )
        for phase, uses in phases:
            with self.subTest(phase=phase):
                sentence = next((s for s in notice.split("。") if phase in s), "")
                for use in uses:
                    self.assertIn(use, sentence)

    def test_cross_day_guidance_distinguishes_reserved_and_delivered_candidates(self):
        policy = (ROOT / "docs/project-rights.md").read_text(encoding="utf-8")
        scenarios = (
            ("未绑定目标日且未预留正式号", ("沿用原候选", "实际交付", "北京时间")),
            ("已绑定目标日或已预留正式号", ("仍未实际交付", "保留", "重新审阅", "冻结", "新候选", "新的发布决定")),
            ("次日仅补验", ("已实际交付", "沿用原候选", "原正式号")),
        )
        for scenario, outcome in scenarios:
            with self.subTest(scenario=scenario):
                rule = next((line for line in policy.splitlines() if scenario in line), "")
                for requirement in outcome:
                    self.assertIn(requirement, rule)
        self.assertRegex(policy, r"发布决定[^。]*候选包摘要[^。]*正式 ZIP 生成后[^。]*附件摘要")

    def test_release_notes_disclose_the_irrevocability_limit(self):
        notes = (AGREEMENT / "release-notes.md").read_text(encoding="utf-8")
        self.assertRegex(notes, r"权利存续[^。]*不得单方撤销[^。]*有效[^。]*强制[^。]*除外")

    def test_guide_identifies_an_unversioned_alternative_license(self):
        guide = (AGREEMENT / "adoption.md").read_text(encoding="utf-8")
        # Use the instructions included with the four forms in the offline package.
        instructions = guide.split('<a id="scope-statements"></a>', 1)[1].split("| 用途 |", 1)[0]
        self.assertRegex(instructions, r"MIT[^。]*(?:无|没有)[^。]*版本号[^。]*名称[^。]*全文")
        self.assertRegex(instructions, r"允夏[^。]*协议 ID[^。]*版本[^。]*SHA-256")

    def test_manual_delivery_can_satisfy_section_five_without_a_tool_digest(self):
        guide = (AGREEMENT / "adoption.md").read_text(encoding="utf-8")
        instructions = guide.split('<a id="scope-statements"></a>', 1)[1].split("| 用途 |", 1)[0]
        # A reader using the packaged guide can identify what must travel with a
        # copy, even when publishing manually without the registry reference.
        delivery = next((p for p in instructions.split("\n\n") if "手工交付" in p), "")
        for field in ("权利声明", "署名", "名称", "确切版本", "全文"):
            self.assertIn(field, delivery)
        self.assertRegex(delivery, r"未另列[^。]*协议 ID[^。]*SHA-256[^。]*不构成违反")

    def test_patent_check_covers_royalties_from_downstream_manufacturing(self):
        template = (AGREEMENT / "templates/CONTRIBUTION-AUTHORIZATION.md").read_text(encoding="utf-8")
        # The upstream contract charges the contributor per device, although
        # granting the license alone incurs no fee. Check the two qualifications
        # for including the claim, and the treatment of non-incremental costs.
        example = next((p for p in template.split("\n\n") if "设备" in p and "对价" in p), "")
        self.assertRegex(example, r"授予[^。]*他人[^。]*实施[^。]*新增")
        self.assertRegex(example, r"有权[^。]*免费[^。]*明确[^。]*自行承担")
        self.assertRegex(example, r"固定费用[^。]*不[^。]*排除")

    def test_provisional_fee_summary_preserves_selected_version_conditions(self):
        template = (AGREEMENT / "templates/CONTRIBUTION-AUTHORIZATION.md").read_text(encoding="utf-8")
        # A contributor may copy this sentence without the dated per-device example.
        sentence = next((s for s in template.split("。") if "临时保护期" in s and "零计收" in s), "")
        self.assertIn("法定专利申请临时保护期内", sentence)
        self.assertRegex(sentence, r"该许可人[^。]*所选版本授权相应内容之日起[^。]*实施")
        self.assertRegex(sentence, r"有权按所选版本[^。]*专利授权与共同安排[^。]*条件处分[^。]*部分按零计收")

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
        templates = ("PROJECT-RIGHTS.md", "content-example.md", "CONTRIBUTION-AUTHORIZATION.md")
        for filename in templates:
            with self.subTest(template=filename):
                text = (AGREEMENT / "templates" / filename).read_text(encoding="utf-8")
                declaration = next(line for line in text.splitlines() if line.startswith(("拟采用声明：", "> ")))
                inputs = {
                    "^许可人名称": "示例教材社",
                    "公开署名": "示例编辑部",
                    "日期": "2026-11-29",
                    "选入|选为": "示例教材第 1 版第 2 章正文",
                    "待核": "作者保留的插画、待核的封面、另行许可的附图及仅转交的图注",
                    "相应许可|各自的许可|原许可人": "附图的原许可，以及乙按同版允夏提供图注的声明（附录二）",
                    "全文": "随书附录一",
                }
                if filename in ("CONTRIBUTION-AUTHORIZATION.md", "content-example.md"):
                    inputs["权限摘要"] = "附录三的授权记录"
                if filename == "CONTRIBUTION-AUTHORIZATION.md":
                    inputs["目标项目"] = "示例教材项目的贡献记录 12"
                if filename == "PROJECT-RIGHTS.md":
                    inputs["备选|适用时"] = "无独立备选授权"
                for prompt, value in inputs.items():
                    # Use the field's purpose, not its exact display text or position.
                    slots = [s for s in re.findall(r"［([^］]+)］", declaration) if re.search(prompt, s)]
                    self.assertEqual(len(slots), 1, (filename, prompt))
                    declaration = declaration.replace("［" + slots[0] + "］", value, 1)
                self.assertNotIn("［", declaration)
                self.assertRegex(declaration, r"仅[^。]*示例教材第 1 版第 2 章正文[^。]*《允夏许可证》")
                self.assertRegex(declaration, r"排除[^。]*作者保留的插画[^。]*仅转交的图注")

    def test_working_grants_separate_optional_attribution_from_the_licensor(self):
        fixed = json.loads((ROOT / "registry/yunxia-license/2026.11.29.json").read_bytes())
        commit = fixed["source"]["commit"]
        for path in sorted((AGREEMENT / "templates").glob("*.md")):
            with self.subTest(template=path.name):
                original = subprocess.check_output(
                    ["git", "show", f"{commit}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT,
                ).decode()
                form, notice = path.read_text(encoding="utf-8").split("## 本模板的复用许可")
                self.assertEqual(notice, original.split("## 本模板的复用许可")[1])
                self.assertIn("公开署名为夏Xià", notice)
                if path.name in ("AI-USAGE.md", "COMPATIBILITY-RECORD.md"):
                    self.assertNotRegex(form, r"(?m)^- (?:许可人|公开署名)：")
                    continue
                self.assertIn(f"/blob/{commit}/{path.relative_to(ROOT).as_posix()}", form)
                self.assertRegex(form, r"(?m)^- 许可人：［[^］]+］")
                self.assertRegex(form, r"(?m)^- 公开署名：［[^］]*未指定时省略")
                declaration = next(line for line in form.splitlines()
                                   if line.startswith(("拟采用声明：", "> ")))
                with_name = re.sub(r"［许可人名称[^］]*］", "示例教材社", declaration).replace(
                    "［指定的公开署名］", "示例编辑部",
                )
                self.assertIn("示例教材社于", with_name)
                self.assertIn("公开署名为示例编辑部。", with_name)
                self.assertNotIn("夏Xià", with_name)
                without_name = declaration.replace("公开署名为［指定的公开署名］。", "")
                self.assertNotIn("公开署名", without_name)
                self.assertIn("［许可人名称", without_name)

    def test_adjacent_fillable_fields_have_markdown_separators(self):
        raw_field = re.compile(r"^[^\s|#>*-][^：\n]{0,50}：\s*［")
        for filename in ("PROJECT-RIGHTS.md", "CONTRIBUTION-AUTHORIZATION.md", "content-example.md"):
            lines = (AGREEMENT / "templates" / filename).read_text(encoding="utf-8").splitlines()
            for n, (first, second) in enumerate(zip(lines, lines[1:]), 1):
                if raw_field.match(first) and raw_field.match(second):
                    with self.subTest(template=filename, line=n):
                        self.assertTrue(first.endswith(("  ", "\\", "<br>", "<br/>", "<br />")),
                                        "Adjacent unmarked fields render as one paragraph")

    def test_forwarded_material_has_its_own_choice_and_source(self):
        for filename in ("PROJECT-RIGHTS.md", "content-example.md"):
            with self.subTest(template=filename):
                lines = (AGREEMENT / "templates" / filename).read_text(encoding="utf-8").splitlines()
                row = next(line for line in lines if line.startswith("| ［") and "按允夏授权" in line)
                choices = row.split("|")[2].strip(" ［］").split("／")
                self.assertIn("按允夏授权", choices)
                self.assertTrue(any("仅转交" in choice for choice in choices), choices)
                forwarding = next(line.split("如果本次只转交上游材料", 1)[1] for line in lines
                                  if "如果本次只转交上游材料" in line)
                omissions, upstream = forwarding.split("。", 1)
                for field in ("许可人", "公开署名", "拟授权句"):
                    self.assertIn(field, omissions)
                self.assertIn("省略", omissions)
                self.assertRegex(upstream, r"上游许可人[^。]*署名[^。]*声明")
                declaration = next(line for line in lines if line.startswith(("拟采用声明：", "> ")))
                self.assertIn("仅转交", declaration)
                self.assertRegex(declaration, r"上游|原许可")
        guide = (AGREEMENT / "adoption.md").read_text(encoding="utf-8").splitlines()
        for role in ("项目", "知识内容"):
            with self.subTest(guide=role):
                example = next(line for line in guide if line.startswith("| " + role + " |"))
                self.assertIn("仅转交", example)
                self.assertRegex(example, r"上游|原许可")

    def test_delivery_guidance_marks_the_version_of_each_rule(self):
        # A direct offline transfer cannot use the newer draft's link option by default.
        for path in ("templates/content-example.md", "adoption.md"):
            with self.subTest(path=path):
                text = (AGREEMENT / path).read_text(encoding="utf-8")
                self.assertRegex(text, r"0\.9\.2-draft\.1[^。\n]*网络[^。\n]*链接")
                self.assertRegex(text, r"离线交付[^。\n]*随附[^。\n]*(?:全文|完整声明)")
                self.assertRegex(text, r"0\.9\.3-draft\.2[^。\n]*有线[^。\n]*无线[^。\n]*链接")
        project = (AGREEMENT / "templates/PROJECT-RIGHTS.md").read_text(encoding="utf-8")
        self.assertRegex(project, r"工作稿[^\n]*可靠[^\n]*(?:遗漏|署名)")

    def test_static_index_delivery_can_be_recorded_without_a_runtime_service(self):
        text = (AGREEMENT / "templates/AI-USAGE.md").read_text(encoding="utf-8")
        # Follow the instructions as a publisher that builds and ships an index offline.
        # Skip the entire runtime section, including any subsections under that heading.
        sections = re.split(r"^## ", text, flags=re.MULTILINE)
        offline_rows = [line for section in sections if not section.startswith("运行")
                        for line in section.splitlines() if line.startswith("|") and "［" in line]
        self.assertTrue(any("语料" in row for row in offline_rows), "Missing input material")
        self.assertTrue(any("索引" in row and re.search("接收|提供给谁", row)
                            for row in offline_rows), "Missing delivered index")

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
                # The version ID identifies the historical draft. A project replacing
                # the fixed reference must not carry a hard-coded stage into the new grant.
                self.assertNotIn("审阅草案", declaration.replace(fixed_name, ""))
                for field in (aid, version, digest):
                    self.assertRegex(declaration, r"(?<![a-zA-Z0-9_.-])" + re.escape(field) + r"(?![a-zA-Z0-9_.-])")
