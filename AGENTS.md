# Agent notes

这个仓库存放与 agent 协作的习惯和工作流。权威正文在仓库文件里。

- 调用 `/miguoliang-mode`、提到 Mi Guoliang，或要求按其风格工作时，先读 `skills/miguoliang-mode/SKILL.md`，再读同目录的 `habits.md`。
- 从 idea 做到产品，或调用 `/rd-path` 时，读 `skills/rd-path/SKILL.md`，再按它的指针读各站合同、状态文件合同和锁执行流程图。
- 锁执行时，进站、检查、确认走 `skills/rd-path/scripts/rd_gate.py`。下一站只认项目仓库 `.rd/state.json` 和产物。
- 站立规则在 `skills/miguoliang-mode/habits.md`。`captures/` 是会话证据；项目产品决定留在 captures，不升成站立规则。
- 新工作流做成 `skills/<name>/SKILL.md`。本仓库工作时，Cursor 通过 `.cursor/skills` 找到这些 skill。
- 改 skill、习惯或本文件时，一条规则只保留一处正文，别处用指针。
