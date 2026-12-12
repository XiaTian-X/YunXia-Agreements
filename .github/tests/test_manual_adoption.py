"""Check the fixed references and forms used for manual adoption."""
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]
AGREEMENT = ROOT / "agreements/yunxia-license"


FORMS = ("PROJECT-RIGHTS.md", "content-example.md", "CONTRIBUTION-AUTHORIZATION.md", "LICENSE-OPTIONS.md")
SLOT = re.compile(r"［([^］]+)］")
HISTORY = "## 历史示例（仅供核对）"


def template(name):
    return (AGREEMENT / "templates" / name).read_text(encoding="utf-8")


def copy_section(name):
    # Use the same visible start and end as someone copying from GitHub.
    _, body = template(name).split("\n## ", 1)
    block, _ = body.split("\n## 填写说明\n")
    return "## " + block.strip()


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
        entry = ROOT / ".yunxia-tool/tooling/yunxia.py"
        result = subprocess.check_output(
            [sys.executable, "-B", str(entry), "agreement", "--repository", str(ROOT),
             "inspect", "--id", "yunxia-license"], cwd=ROOT
        )
        snapshot = json.loads(result)["source_snapshot"]
        for policy in ("docs/project-rights.md", "docs/principles.md"):
            with self.subTest(policy=policy):
                self.assertEqual(snapshot["dependencies"][policy],
                                 hashlib.sha256((ROOT / policy).read_bytes()).hexdigest())

    def test_historical_declaration_separates_selected_and_reserved_material(self):
        # The retained draft example must remain usable under its original terms.
        templates = ("PROJECT-RIGHTS.md", "content-example.md", "CONTRIBUTION-AUTHORIZATION.md")
        for filename in templates:
            with self.subTest(template=filename):
                text = (AGREEMENT / "templates" / filename).read_text(encoding="utf-8")
                declaration = next(line for line in text.split(HISTORY)[1].splitlines() if line.startswith(("拟采用声明：", "> ")))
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
                declaration = next(line for line in form.split(HISTORY)[1].splitlines()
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
                for field in ("许可人", "公开署名", "授权决定"):
                    self.assertIn(field, omissions)
                self.assertIn("省略", omissions)
                self.assertRegex(upstream, r"上游许可人[^。]*署名[^。]*声明")
                # Transfer only. Keep the table but omit the complete grant.
                table, grant = copy_section(filename).split("### 本次授权")
                self.assertIn("仅转交", grant)
                self.assertIn("原许可人", grant)
                self.assertNotRegex(table, r"采用状态：|公开署名：|版本策略：|基准许可：")
                source = "上游乙的声明及署名见附录二"
                values = ["教程 r3", "图注", "仅转交"]
                if filename == "PROJECT-RIGHTS.md":
                    values.extend(["作者乙", "上游乙", source, "随书附录二"])
                else:
                    values.append(source)
                self.assertEqual(len(SLOT.findall(table)), len(values))
                inputs = iter(values)
                result = SLOT.sub(lambda _: next(inputs), table)
                self.assertIn("| 仅转交 |", result)
                self.assertIn(source, result)
                self.assertNotRegex(result, r"已采用|按允夏授权|yunxia-license")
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
        text = copy_section("AI-USAGE.md")
        # Follow the instructions as a publisher that builds and ships an index offline.
        # Skip the entire runtime section, including any subsections under that heading.
        sections = re.split(r"^### ", text, flags=re.MULTILINE)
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

    def test_selection_of_material_does_not_strip_the_standard_grant(self):
        terms = (AGREEMENT / "LICENSE.md").read_text(encoding="utf-8").split("\n## 9. ", 1)[1]
        self.assertIn("不因声明列举权利而删减第 3、4 节的授权", terms)
        self.assertIn("许可人仅有部分许可权限的，超出其权限的部分须另核依据", terms)
        self.assertIn("有权许可修改和分发却仅允许复制", terms)
        self.assertIn("不能仅凭这种相互矛盾的声明认定已按本许可证授权", terms)
        self.assertIn("漏附原选版声明，也不自动消灭依原声明取得的选择权", terms)

    def test_target_project_alone_does_not_imply_consent_to_merge(self):
        name = "CONTRIBUTION-AUTHORIZATION.md"
        form = copy_section(name)
        self.assertIn("确切目标版本", form)
        self.assertNotIn("同意并入", form)
        self.assertNotIn("明确同意", form)
        instructions = template(name).split("## 填写说明")[1].split(HISTORY)[0]
        self.assertIn("单凭提交补丁、填写目标版本或留空，均不推定同意并入", instructions)
        self.assertIn("> 许可人明确同意将本声明选入的贡献并入本声明所列的确切目标项目版本。", instructions)

    def test_copy_sections_do_not_depend_on_repository_layout(self):
        for name in (*FORMS, "AI-USAGE.md", "COMPATIBILITY-RECORD.md"):
            with self.subTest(template=name):
                block = copy_section(name)
                self.assertNotRegex(block, r"\]\(|<!--|待填|草案|历史示例|本模板|模板授权|0\.9\.")
                self.assertNotIn("\n## ", block)
                self.assertIn("填写说明", template(name).split("\n## ", 1)[0])
                for table in re.findall(r"(?:^\|.*\|$\n?){2,}", block, re.M):
                    rows = table.strip().splitlines()
                    self.assertGreaterEqual(len(rows), 3)
                    self.assertEqual({row.count("|") for row in rows}, {rows[0].count("|")})

    def test_auxiliary_records_can_be_copied_without_granting_rights(self):
        for name, counts in (("AI-USAGE.md", [6, 4, 5, 3]), ("COMPATIBILITY-RECORD.md", [10, 4, 8])):
            with self.subTest(template=name):
                form = copy_section(name)
                tables = re.findall(r"(?:^\|.*\|$\n?){2,}", form, re.M)
                self.assertEqual([t.splitlines()[0].count("|") - 1 for t in tables], counts)
                for table in tables:
                    for row in table.strip().splitlines()[2:]:
                        self.assertEqual(len(SLOT.findall(row)), row.count("|") - 1)
                result = SLOT.sub(lambda m: "P1" if m[1] == "路径编号" else "公开资料一", form)
                self.assertNotRegex(result, r"［|］|采用状态：|已采用|拟采用|本次授权|待填|填写说明")
                if name == "COMPATIBILITY-RECORD.md":
                    self.assertEqual(result.count("| P1 |"), 3)

    def test_compatibility_record_tracks_both_receipts(self):
        form = copy_section("COMPATIBILITY-RECORD.md")
        self.assertEqual(form.count("［路径编号］"), 3)
        row, = [line for line in form.splitlines() if "跟随后续版本" in line]
        base, chosen = row.split("|")[3:5]
        for field in (base, chosen):
            for detail in ("协议 ID", "版本", "正文 SHA-256", "全文位置", "正式发布登记", "完成回执"):
                self.assertIn(detail, field)
        self.assertIn("本路径适用条件", form)
        self.assertIn("待补证据或未解决问题", form)
        self.assertNotIn("交付条件／待补证据", template("COMPATIBILITY-RECORD.md"))

    def test_complete_declarations_cover_plan_grant_attribution_and_version_choice(self):
        version = "2099.01.01"
        digest = hashlib.sha256(b"fictional base text").hexdigest()
        for name, planned, follow, credit in product(FORMS, (True, False), (True, False), (True, False)):
            with self.subTest(template=name, plan=planned, follow=follow, credit=credit):
                form = copy_section(name)
                if planned:
                    form = re.sub(r"(?m)^- 授权日期或记录：.*\n", "", form)
                if not credit:
                    form = re.sub(r"(?m)^- 公开署名：.*\n", "", form)

                def fill(match):
                    field = match[1]
                    if "／" in field:
                        choices = field.split("／")
                        if "已采用" in field:
                            return choices[0 if planned else 1]
                        if "跟随后续版本" in field:
                            return choices[1 if follow else 0]
                        choice = "拟按允夏授权" if planned else "按允夏授权"
                        self.assertIn(choice, choices)
                        return choice
                    values = {
                        "名称及版本": "教程 r3", "可用路径": "第三章", "文件、页码": "第三章",
                        "身份与事实": "作者甲", "按权利类别": "权利人甲", "许可人（": "原声明见附录甲",
                        "针对真实产物": "随书附录甲", "按该对象": "权利人甲，原声明见附录甲",
                        "文件路径": "教程 r3 第三章", "章节、图像": "教程 r3 第三章",
                        "选入的文件": "教程 r3 第三章", "分别列明创作": "作者甲享有相应权利",
                        "文件、片段、权重": "教程 r3 第三章", "适用依据": "另见附录丙",
                        "个人或组织名称": "夏 Xià", "如已指定": "夏 Xià",
                        "实际授权日期": "2099-02-01", "确切版本": version,
                        "正文摘要": digest, "仅转交": "上游封面", "其他独立许可": "示例许可 B 版",
                        "其他许可全文": "附录乙", "基准版全文": "附录甲",
                        "项目名称": "示例项目 r3，提交 12", "对应材料": "上游乙，见附录丙",
                        "实际许可权限": "本人有权许可", "选项 A": "作者原稿", "选项 B": "同一章作者原稿",
                    }
                    matches = [v for key, v in values.items() if field.startswith(key)]
                    self.assertEqual(len(matches), 1, field)
                    return matches[0]

                result = SLOT.sub(fill, form)
                self.assertNotRegex(result, r"［|］|／|待填|未指定|选填|模板|草案")
                self.assertIn("- 许可人：夏 Xià\n", result)
                self.assertNotRegex(result, r"夏Xià|[\u4e00-\u9fff\u3000]夏 Xià|夏 Xià[\u4e00-\u9fff\u3000]")
                self.assertEqual(result.count("公开署名："), int(credit))
                if credit:
                    self.assertIn("- 公开署名：夏 Xià\n", result)
                self.assertEqual(result.count("拟采用。"), int(planned))
                self.assertEqual(result.count("已采用。"), int(not planned))
                self.assertEqual(result.count("2099-02-01"), int(not planned))
                if planned:
                    self.assertIn("尚未据此授权", result)
                    self.assertNotIn("按《允夏宽松许可证》的全部条款授权", result)
                    self.assertNotIn("授权日期或记录：", result)
                self.assertEqual(result.count("跟随后续版本"), int(follow))
                self.assertEqual(result.count("固定版本"), int(not follow))
                if follow:
                    self.assertIn("同一协议 ID 的任一后续正式版", result)
                    self.assertIn("完整履行所选一版", result)
                for fact in ("教程 r3 第三章", "排除范围：上游封面", "附录甲"):
                    self.assertIn(fact, result)
                for fact in ("yunxia-license", version, digest):
                    self.assertEqual(result.count(fact), 1)
                if name == "LICENSE-OPTIONS.md":
                    a, b = [line for line in result.splitlines() if re.match(r"^\| [AB] \|", line)]
                    self.assertIn(version, a)
                    self.assertIn(digest, a)
                    self.assertIn("完整适用该许可", a)
                    self.assertIn("示例许可 B 版", b)
                    self.assertIn("附录乙", b)
                    self.assertNotIn("跟随", b)
                    strategy, = [l for l in result.splitlines() if l.startswith("选项 A 的版本策略：")]
                    # The table owns the exact edition. Prose must not introduce a second one.
                    self.assertNotRegex(strategy, r"\d+\.\d+\.\d+|[a-f0-9]{64}")
                    self.assertIn("不改变其他独立许可的条件", strategy)
                    if not planned:
                        self.assertIn("完整履行该项条件", result)
                elif not planned:
                    self.assertIn("在其有权许可的范围内按《允夏宽松许可证》的全部条款授权", result)
                if name in ("PROJECT-RIGHTS.md", "content-example.md"):
                    self.assertIn("| 拟按允夏授权 |" if planned else "| 按允夏授权 |", result)

    def test_declarations_identify_the_fixed_text_in_the_registry(self):
        # These examples cite the pre-rename draft, independent of the working revision base.
        aid, version = AGREEMENT.name, "0.9.3-draft.2"
        entry = json.loads((ROOT / "registry" / aid / (version + ".json")).read_bytes())
        self.assertEqual((entry["agreement_id"], entry["version"]), (aid, version))
        digest = entry["sha256"]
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
                lines = template(filename).split(HISTORY)[1].splitlines()
                declaration = "\n".join(line for line in lines if line.startswith(start))
                self.assertIn(fixed_name, declaration)
                # The version ID identifies the historical draft. A project replacing
                # the fixed reference must not carry a hard-coded stage into the new grant.
                self.assertNotIn("审阅草案", declaration.replace(fixed_name, ""))
                for field in (aid, version, digest):
                    self.assertRegex(declaration, r"(?<![a-zA-Z0-9_.-])" + re.escape(field) + r"(?![a-zA-Z0-9_.-])")
