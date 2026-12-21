# 团队协作与过程管理取证清单

程序设计文档须有“团队协作与过程管理”章节，配图和说明。下表仅为集成分支在 3ef3bfd 时的 Git 统计快照，按作者名归组，排除合并提交。包含仓库初始化、文档和测试，行数不能直接换算为个人贡献比例。

| Git 作者 | 非合并提交 | 新增行 | 删除行 |
| --- | ---: | ---: | ---: |
| wyz-water | 12 | 1944 | 32 |
| l-library | 10 | 1771 | 123 |
| zcr324 | 9 | 391 | 25 |
| Creeperwww | 1 | 550 | 6 |

IR 原始提交 2340cd7 通过合并提交 910ef7d 进入集成分支。最终合并后按 main 重新统计，核实账号与姓名、分工的映射。可用 git log --no-merges --numstat --format="%h %an %ad %s" --date=short origin/main 复核。注意合并策略可能影响统计。

## 提交前应收集的图文证据

| 证据 | 截图入口与说明 |
| --- | --- |
| 贡献分布 | [Contributors](https://github.com/wyz-water/mini-c-compiler/graphs/contributors) 与活跃度图。解释开发阶段及作者对应关系 |
| 迭代过程 | [集成分支历史](https://github.com/wyz-water/mini-c-compiler/commits/feature/integration/) 和最终主线，保留时间、提交说明、增删行数 |
| 分工和跟踪 | [Issue #3](https://github.com/wyz-water/mini-c-compiler/issues/3) 仅说明语法模块。另收集其他成员的实际任务、负责人、进展、文档与测试安排。可用脱敏的分工记录和 C、D 接口确认记录补充 |
| 合并与评审 | [词法 PR](https://github.com/wyz-water/mini-c-compiler/pull/2)、[语法 PR](https://github.com/wyz-water/mini-c-compiler/pull/4)，另补 IR 及集成 PR。截取实际讨论、修改、审核与合并状态 |

## 交付检查

- 提交源代码、Word 或 PDF 程序设计文档、答辩 PPT，并确认教师和助教能访问仓库。答辩周周三 23:59 前在 Canvas 期末项目作业提交。
- 文档覆盖方案、设计、实现、测试及协作。末尾附 GenAI 使用情况说明。D 部分已有 Codex 辅助生成集成代码、测试、求和样例与文档，并辅助运行验证。须如实记录实际使用范围、人工核查与自主实现情况。
- 课程禁止直接复制粘贴模型生成的代码。成员须自主实现并能解释核心逻辑。合并前逐项审查已有 AI 辅助内容，不能以通过测试替代自主实现或以此清单替代真实证据。
- 评分为功能 40%、文档 20%、答辩 20%、过程与合作 15%、按时提交 5%。答辩安排为演讲 10 分钟、问答 5 分钟。
