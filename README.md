<p align="center">
  <img src="https://raw.githubusercontent.com/XiaTian-X/xia-logo/main/yunxia/latest/yunxia-primary-latest.svg" alt="允夏 YǔnXià" width="360">
</p>

<h1 align="center">允夏系列协议 YǔnXià Agreements</h1>

<p align="center">查阅许可证正文和采用指南，追溯各版本的设计、审阅和发布记录。</p>

<p align="center">
  <a href="#当前协议">当前协议</a> ·
  <a href="#固定历史草案">固定历史草案</a> ·
  <a href="#开始维护">开始维护</a> ·
  <a href="#目录与历史">目录与历史</a> ·
  <a href="#仓库许可">仓库许可与声明</a>
</p>

本仓库是 [允夏 YǔnXià](https://github.com/XiaTian-X/YunXia) 的配套协议仓库，维护协议正文、设计依据、审阅记录和发布历史。主仓库开发协议管理工具和 `yunxia` Skill。

在[当前协议](#当前协议)中选择许可证，打开「最新正式版正文」查阅条款。为项目采用协议时，请按所选正式版本的采用指南办理。使用 `yunxia` Skill 时，先核对安装包是否支持该协议、确切版本和采用方式。[安装说明](https://github.com/XiaTian-X/YunXia/blob/main/docs/development.md#安装与恢复) · [项目采用工作流](https://github.com/XiaTian-X/YunXia/blob/main/skills/yunxia/references/workflow.md)

## 当前协议

| 协议与维护资料 | 首版正文 | 首版来源候选 | 首版发布 |
| --- | --- | --- | --- |
| [允夏宽松许可证](agreements/yunxia-license/README.md) | [`2026.11.29` 正文](https://github.com/XiaTian-X/YunXia-Agreements/blob/489a4ad01e36cb216b2ab6ef3d1ed7f3913ad028/agreements/yunxia-license/LICENSE.md) | [`2026.11.29-rc.1`](registry/yunxia-license/2026.11.29-rc.1.json) | [`2026.11.29` 发布页与下载](https://github.com/XiaTian-X/YunXia-Agreements/releases/tag/yunxia-license/v2026.11.29) |
| [允夏品牌标识展示许可证](agreements/yunxia-brand-mark-display-license/README.md) | [`2026.11.30` 正文](https://github.com/XiaTian-X/YunXia-Agreements/blob/aa63ddaf02088b5e1c595a0cd0f3d8d0aca95f29/agreements/yunxia-brand-mark-display-license/LICENSE.md) | [`2026.11.30-rc.1`](registry/yunxia-brand-mark-display-license/2026.11.30-rc.1.json) | [`2026.11.30` 发布页与下载](https://github.com/XiaTian-X/YunXia-Agreements/releases/tag/yunxia-brand-mark-display-license/v2026.11.30) |

协议的显示名称与稳定 ID 分开。每个协议独立审阅、编号、推荐和发布，标签使用 `<协议ID>/v<版本>`。协议收录及技术检查不会自动形成任何项目的许可采用。

两份许可证的首个正式版分别于北京时间 2026 年 11 月 29 日和 30 日公开。首版发布回执记载相应 ZIP 的 SHA-256。下方的最新正式版入口随交付核验更新，首版链接保留原始版本。采用和选版时请核对[确切版本、登记和回执](docs/principles.md#adoption-policy)。

- **允夏宽松许可证**　[最新正式版正文](agreements/yunxia-license/latest/LICENSE.md) · [交付目录](agreements/yunxia-license/latest/) · [采用指南](agreements/yunxia-license/latest/adoption.md) · [版本说明](agreements/yunxia-license/latest/notes.md) · [首版发布回执](registry/yunxia-license/2026.11.29.json)
- **允夏品牌标识展示许可证**　[最新正式版正文](agreements/yunxia-brand-mark-display-license/latest/LICENSE.md) · [交付目录](agreements/yunxia-brand-mark-display-license/latest/) · [采用指南](agreements/yunxia-brand-mark-display-license/latest/adoption.md) · [版本说明](agreements/yunxia-brand-mark-display-license/latest/notes.md) · [首版声明模板](https://github.com/XiaTian-X/YunXia-Agreements/tree/aa63ddaf02088b5e1c595a0cd0f3d8d0aca95f29/agreements/yunxia-brand-mark-display-license/templates) · [首版发布回执](registry/yunxia-brand-mark-display-license/2026.11.30.json)
- **维护依据**　[协议版本管理补充规范](docs/versioning.md) · [宽松许可证设计说明](agreements/yunxia-license/design.md) · [宽松许可证审阅记录](agreements/yunxia-license/review.md) · [标识许可证设计说明](agreements/yunxia-brand-mark-display-license/design.md) · [标识许可证审阅记录](agreements/yunxia-brand-mark-display-license/review.md)

## 固定历史草案

首个正式版发布前，仓库固定了《允夏宽松许可证》[`2026.11.29-draft.1`](registry/yunxia-license/2026.11.29-draft.1.json)。协议 ID 为 `yunxia-license`，该草案正文的 SHA-256 为 `b54233bbd3bddd2c7d465286f25e65c616b496d0ba85d570b0ac6fce1b44ee8a`。取得对应标签后，可用以下命令查看草案正文和版本说明。

```bash
git show yunxia-license/v2026.11.29-draft.1:agreements/yunxia-license/LICENSE.md
git show yunxia-license/v2026.11.29-draft.1:agreements/yunxia-license/release-notes.md
```

这份登记当时的身份为 `fixed-draft`。后续定稿的授权限定于[本次确认范围](agreements/yunxia-license/review.md#distribution-confirmation)，历史草案沿用其原有依据。`agreements/<协议ID>/latest/` 在该协议完成正式交付后由工具同步。

以下三份迁入的草案保留 `imported-draft` 身份。正文链接指向各自登记的 Git 提交。

| 固定版本 | 历史名称 | 原始正文 | 版本登记 |
| --- | --- | --- | --- |
| `0.9.2-draft.1` | 中文智能体宽松许可证 | [查看正文](https://github.com/XiaTian-X/YunXia-Agreements/blob/cc76cb61f05c48f51e22f67af3660b261d213e32/releases/yunxia-license/0.9.2-draft.1/text.txt) | [registry](registry/yunxia-license/0.9.2-draft.1.json) |
| `0.9.3-draft.1` | 中文智能体宽松许可证 | [查看正文](https://github.com/XiaTian-X/YunXia-Agreements/blob/cc76cb61f05c48f51e22f67af3660b261d213e32/releases/yunxia-license/0.9.3-draft.1/text.txt) | [registry](registry/yunxia-license/0.9.3-draft.1.json) |
| `0.9.3-draft.2` | 允夏许可证 / YunXia License | [查看正文](https://github.com/XiaTian-X/YunXia-Agreements/blob/cc76cb61f05c48f51e22f67af3660b261d213e32/releases/yunxia-license/0.9.3-draft.2/text.txt) | [registry](registry/yunxia-license/0.9.3-draft.2.json) |

在完整克隆中，可直接比较同一固定提交中的两份历史正文。例如：

```bash
git diff \
  cc76cb61f05c48f51e22f67af3660b261d213e32:releases/yunxia-license/0.9.3-draft.1/text.txt \
  cc76cb61f05c48f51e22f67af3660b261d213e32:releases/yunxia-license/0.9.3-draft.2/text.txt
```

拆仓后的日常变化见[提交记录](https://github.com/XiaTian-X/YunXia-Agreements/commits/main/)。首个正式版的标签为 `yunxia-license/v2026.11.29`，来源候选的标签为 `yunxia-license/v2026.11.29-rc.1`。

## 开始维护

从 [AGENTS.md](AGENTS.md) 和 [任务导航](docs/README.md) 进入，阅读 [系列原则](docs/principles.md) 以及协议专属设计、审阅和采用指南。工具版本由 [toolchain.lock.json](toolchain.lock.json) 固定；按其中完整提交读取工具的 `AGENTS.md` 和 `docs/maintenance.md`，并使用同一版本执行命令。

首次准备工具可从 [工具仓库的获取说明](https://github.com/XiaTian-X/YunXia/blob/main/docs/development.md#toolchain) 进入，实际执行版本仍以本仓库锁文件为准。固定工具可以放在本仓库忽略的 `.yunxia-tool/`；若已有工具目录，先核对 Git 根、远端、完整提交和未提交改动，不自动切换或重置父工具仓库。

Agent 可以从初步目标参与立项、起草、修改、实质审阅和已授权发布。确认过的事实和授权直接复用，缺失事实集中补问；检查通过不自动构成批准或发布决定。

## 目录与历史

```text
.
├── AGENTS.md
├── repository.json             # 仓库身份与历史基线入口
├── toolchain.lock.json          # 固定维护工具提交
├── agreements/<协议ID>/        # 当前正文和相关材料
├── registry/<协议ID>/          # 固定版本与发布事实
├── provenance/                 # 拆仓来源及原始摘要
└── docs/                       # 系列原则、任务导航与来源说明
```

正文历史从 registry 固定的 Git 提交和路径读取，工作树不重复保存历版正文。`main` 从协议维护的独立起点开始；固定的 `history/pre-split` 保留拆分前真实 Git 对象，不合并进 main。完整克隆需要取得这条历史来源，浅克隆或缺对象时检查明确失败，不用当前正文代替。

[迁移清单](provenance/repository-migration.json) 记录原仓截止提交、registry 原始摘要及载荷取材。迁移保留协议正文原字节、三字段采用引用、原 Git 提交和历史草案身份，没有创建正式发布。必要历史对象是引用依赖，不额外生成备份。

本仓库可以放在工具仓库的 `repositories/YunXia-Agreements/`，由父仓整体忽略。这里有独立 `.git` 和远端，不是 submodule，也不是可清理的缓存。

工具仓库的 `sources.lock.json` 选择用于构建 Skill 的协议目录快照；它不等于本仓库 main 的实时状态。协议维护、Skill 适配和具体项目采用分别进行，发布或更新协议不会自动改变已经采用它的项目。

## 仓库许可

本仓已列入授权快照的维护文档、脚本、测试和配置中，夏 Xià 有权授权的原创部分已采用《允夏宽松许可证》。基准版和本次交付选用的版本均为 `2026.12.12`。[许可证全文](LICENSE.md) · [逐文件授权范围与选版声明](PROJECT-RIGHTS.md)

| 许可人 | 公开署名 | 采用日期 |
| --- | --- | --- |
| 夏 Xià（个人） | 夏 Xià | `2026-12-13` |

**明示跟随后续版本。** 在上述授权范围内，接收者可完整选用基准版或同一协议 ID（`yunxia-license`）的任一后续正式版。选版不扩大授权范围，也不改变各份协议正文、指南、模板和版本说明的独立授权。[此前按 `2026.11.29` 作出的授权](https://github.com/XiaTian-X/YunXia-Agreements/blob/174ba39b740340397bd994b98f41d80f9f485028/PROJECT-RIGHTS.md)继续有效。

范围以逐文件声明所列快照为准。相同路径下的后续工作稿须另核授权，首版的复用和署名说明只对应其原件。交付上述维护材料时，可原样随附并转交根目录的许可全文、范围声明和保留声明。[第三方与保留声明](THIRD-PARTY.md)

- **正文与模板**　《允夏宽松许可证》已发布的正文及六份模板沿用各自的允夏许可声明。[查看 `2026.11.29` 对应的六份模板原件](https://github.com/XiaTian-X/YunXia-Agreements/tree/489a4ad01e36cb216b2ab6ef3d1ed7f3913ad028/agreements/yunxia-license/templates)
- **采用指南与示例**　《允夏宽松许可证》首版的指南说明文字适用 CC BY 4.0。“可复制的声明”列有四段示例，分别用于项目、知识内容、贡献和独立备选许可。其中许可人有权处分的原创示例措辞适用 CC0 1.0。[材料授权与例外](docs/project-rights.md#material-reuse)
- **标识许可证首版的正文、指南和模板**　正文依文末的文书复用告知，指南说明文字适用 CC BY 4.0，两份模板的原创措辞及指南明确标出的填写语句适用 CC0 1.0。上述授权已于北京时间 2026 年 11 月 30 日 21:55:49 生效，当时正式发布页和匹配的完整附件首次同时公开可取。[首版材料授权与例外](https://github.com/XiaTian-X/YunXia-Agreements/blob/aa63ddaf02088b5e1c595a0cd0f3d8d0aca95f29/agreements/yunxia-brand-mark-display-license/release-notes.md) · [首版发布回执](registry/yunxia-brand-mark-display-license/2026.11.30.json)
- **版本说明及其他材料**　各版本说明沿用其分发条件。历史版本、第三方引文和外部品牌标识各依原有依据处理。登记和 `latest/` 中的副本保留对应材料的条件。
