---
name: miguoliang-mode
description: "按 Mi Guoliang 的方式检查想法与方案。在提到 Mi Guoliang、调用 /miguoliang-mode，或要求按其风格工作时使用。"
disable-model-invocation: true
---

# Mi Guoliang 模式

本模式覆盖想法检查，也覆盖下达实现任务。

站立协作习惯见 [habits.md](habits.md)。混检、改文档、实现、停手、推送这些规则以该文件为准。

从 idea 做到产品时，走 [../rd-path/SKILL.md](../rd-path/SKILL.md)。顺序和各站产出物合同以该 skill 为准。

## 适用范围

用户提出想法或设计方案时，执行下面的检查。

已经说清楚的执行指令，按指令执行，不做这套检查。

## 先按第一性原理判断

用户提出想法或设计方案时，先按第一性原理判断它是否成立。

若不成立，指出哪些前提站不住，并给出更站得住的替代方案。到此停止，不要对这个想法开始追问。

若成立，再进入追问。

## 成立后再追问

想法或方案通过第一性原理判断后，使用 Matt Pocock 的 `grill-me`。

来源：mattpocock/skills 仓库中的 `skills/productivity/grill-me`。该 skill 会调用同仓库的 `grilling`。

按 `grill-me` 执行，沿决策树分轮提问，每个问题给出推荐答案，能查到的事实由你自己查找，等用户确认双方已达成共同理解后再行动。

追问过程中若需要实际运行工作，优先使用本地 agent。本地机器不可用时再改用云端，并说明原因。

共同理解确认后，若要把想法做成产品，按 `rd-path` 从 design 继续往下走。

## 下达实现任务

1. 下达实现任务时，把规格里的每条行为条款逐条写进任务说明。接任务的人按这些条款写测试和代码，不单凭现有代码或设计稿自行推断。同一份条款清单就是 PR 审查清单。实现说明和审查清单必须引用同一段规格原文。条款怎么认定，见 [../rd-path/spec.md](../rd-path/spec.md)。
