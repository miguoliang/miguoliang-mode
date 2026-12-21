# miguoliang-mode

存放与 agent 协作的习惯和工作流，方便以后复用。

项目里的产品决定不放这里。那些留在对应项目仓库。

本仓库以 MIT 许可发布，见 [`LICENSE`](LICENSE)。

## 现在有什么

| 路径 | 作用 |
| --- | --- |
| [`skills/miguoliang-mode/SKILL.md`](skills/miguoliang-mode/SKILL.md) | 协作模式：想法检查、下达实现任务 |
| [`skills/miguoliang-mode/habits.md`](skills/miguoliang-mode/habits.md) | 站立习惯：混检、改文档、实现、停手、推送 |
| [`skills/rd-path/lock-flow.md`](skills/rd-path/lock-flow.md) | 从 idea 到产品：设计、执行、验证、交付的流程图与各站说明 |
| [`captures/`](captures/) | 从具体项目会话里摘下来的原话和提炼，作为证据 |
| [`AGENTS.md`](AGENTS.md) | 给 agent 的入口指针 |
| [`.cursor/skills`](.cursor/skills) | 指向 `skills/`，本仓库打开时 Cursor 能读到这些 skill |

`captures/personal-agent-habits.md` 是 personal-agent 开题到实现前的完整摘录，含通道设计等项目决定。

`captures/personal-agent-push-gate.md` 是 personal-agent 仓库里另一份 `miguoliang-mode`：推送前跑规格条款检查。它依赖该项目的脚本，所以先作为项目工作流证据保存。

## 以后怎么加

1. 会话里纠正过 agent、或定下一条可复用的协作方式时，在 `captures/` 新增一条：原话、一句提炼、来源。
2. 若它说的是怎么和 agent 协作，而不是某个项目的产品决定，把它写进 `skills/miguoliang-mode/habits.md`。
3. 若它是研发主路径上的顺序或产出物合同，改 `skills/rd-path/`。
4. 若它是另一套要按步骤跑的流程，在 `skills/` 下新建一个 skill。

## 在其他项目里用

把本仓库的 `skills/` 装到个人 skill 目录，或在目标项目里链到这里，其他项目才能读到。
