# personal-agent 推送前检查

来源：`personal-agent/.cursor/skills/miguoliang-mode/SKILL.md`。这是该项目自己的工作流，依赖 `python scripts/spec_clause_check.py`。先作为证据保存。换到没有这套脚本的项目时，不能原样当站立规则用。

原文：

```markdown
---
name: miguoliang-mode
description: "miguoliang's agent style for the spec clause check and spec review before a push. Use for miguoliang, /miguoliang-mode, or requests to work in their style."
disable-model-invocation: true
---

# Miguoliang mode

Before pushing, the assistant must run `python scripts/spec_clause_check.py` with the PR number, and an LLM review of the diff against the corresponding spec sections. If anything is red, fix it locally and re-run until both are green. Only then push. GitHub should only receive clean commits.
```
