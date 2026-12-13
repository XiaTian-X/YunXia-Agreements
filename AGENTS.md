# Agent 工作入口

本仓库维护允夏系列协议的正文、设计、审阅、版本登记和发布事实。管理工具及项目采用 Skill 在独立的 YunXia 工具仓库开发。

从 [任务导航](docs/README.md) 进入流程，先读 [系列原则](docs/principles.md) 和目标协议材料。按 [toolchain.lock.json](toolchain.lock.json) 的仓库地址与完整提交读取对应工具的 `AGENTS.md`、`docs/maintenance.md` 和实际 CLI，不能把最新工具分支或父仓当前 HEAD 当成已固定版本。固定工具可在忽略的 `.yunxia-tool/` 执行目录准备；已有目录先核对独立 Git 根、远端、提交和工作树，不重置已有改动。

设定目标版本、固定草案或候选、准备或恢复正式发布时，必须按[协议版本号规范](docs/versioning.md)选号并核对日期、占用情况和工具支持范围。

本仓库即使放在工具仓库的 `repositories/` 内也独立提交和推送。执行前核对 Git 顶层路径、协议 ID、分支和远端，协议发布目标是本仓库；缺少本仓库时不向上操作父仓。

用户只有目标时，由 Agent 按通用维护流程梳理立项、起草、修改和审阅，复用已确认事实及授权，只补问影响下一步的缺口。分析建议、用户决定和待核事实分开保存；真实审阅和发布决定不能由测试通过或迁移推导。已有授权内的操作持续完成，不反复确认。

设计依据和取舍写入协议 `design.md`，审阅发现和未决项写入 `review.md`，批准、固定版本和发布事实由工具写入协议元数据及 registry。续接任务先检查实际 Git、协议、审阅及发布状态，不只依据聊天进度，不另建重复状态库。

固定正文、版本引用、迁移清单和历史来源不得改绑。`history/pre-split` 保留已有引用必需的真实 Git 对象，不合并进协议 main，也不在工作树重建历版正文副本。不创建全仓备份、Git bundle 或长期安装副本；事务失败先保留现场并按工具流程恢复。

按工具维护指南分别完成所需检查和已授权的提交、推送。排除私有证据、密钥及生成物，保留其他未提交工作。交付时报告实际修改、提交和远端状态、审阅未决项以及发布是否真正完成；不以创建标签或写入 prepared 记录代替发布完成。

## 按需采用 规夏 GuīXià（1.x 正式版）

仅适用于 [允夏系列协议 YǔnXià Agreements](https://github.com/XiaTian-X/YunXia-Agreements) 仓库。工具仓、模板使用方和实际项目各自决定采用范围。仅查命令、运行无关测试或按固定输入离线核验、重建协议交付物时，不取清单和正文。离线审查文档仍按下列规则核对。

- 编写、改动、审查根 `README.md` 或会改变该页的生成源 → `docs/project-readme.md`。协议入口与仓库自身许可分开判断。完整审查按内容叠加名称、署名等主题。
- 展示名、图标替代文本、跨仓称谓或 GitHub About → `docs/project-naming.md`。同提交另取 `registry/projects.toml`（清单外），按 `projects.yunxia-agreements` 和仓库地址核对本仓身份和标题，按 `related_project`、`logo_project` 核对主仓和共用图标。
- 个人公开署名 → `docs/personal-attribution.md`。区分现行说明与指定保留的署名、固定原文、历史授权及第三方声明。
- 制定、分配或审查协议发布号 → `docs/project-versioning.md`。各协议 ID 独立按本仓日期规则编号，保留迁入版本。仅引用版本不触发。
- 通用文档约定与审查汇总 → `docs/project-standard.md`。变更规划、风险分档与交付验收 → `docs/development-workflow.md`，普通或高风险变更单再取 `docs/templates/change-brief.md`，复用等价记录。调整采用范围或接入方式 → `docs/adoption.md`。

首次命中只读一次 `https://raw.githubusercontent.com/XiaTian-X/GuiXia/main/latest/manifest.json`。清单须为非空 JSON 对象，仅含四字段，各层键不重复。`version` 限主版本 1、无前导零的三段十进制正式号，`released_at` 为不晚于北京时间当天的有效日期 `YYYY-MM-DD`，`source_commit` 为 40 位小写十六进制，`files` 按原路径列 64 位小写十六进制 SHA-256。

用 `https://raw.githubusercontent.com/XiaTian-X/GuiXia/{source_commit}/{原路径}` 逐份读取，规范及模板按清单校验原始字节后再用。审查须读到适用条文、表格和例外，区分必须项与建议项，按「通过／不通过／待确认／不适用」判定。任务扩围复用同一清单和提交，每个路径只取一次。报告版本、完整提交及校验结果。

不可读、字段无效、缺项、越界或校验失败时，相关符合性记「待确认」，越界提示评估迁移。不改读开发稿、自选旧版或混用来源。仅有维护者确认的固定回退提交时才整次重核并说明，目前未设。本仓工具链锁、审阅、授权和发布流程照常执行，接入不改变采用事实。规则冲突时列明依据，暂停受影响的改动。
