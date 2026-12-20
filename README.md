# miguoliang-mode

存放与 agent 协作的习惯和工作流，方便以后复用。

项目里的产品决定不放这里。那些留在对应项目仓库。

## 现在有什么

| 路径 | 作用 |
| --- | --- |
| `skills/miguoliang-mode/` | 协作模式：想法检查、实现任务、站立习惯 |
| `skills/rd-path/` | 研发铁律第一版：顺序、产出物合同、锁执行 |
| `skills/rd-path/state.md` | 项目仓库 `.rd/state.json` 的格式 |
| `skills/rd-path/scripts/rd_gate.py` | 进站、检查、确认的裁判脚本 |
| `skills/rd-path/workflows/rd-design.js` | design 单站 Grok workflow |
| `skills/rd-path/lock-flow.md` | 锁执行流程图 |
| `captures/` | 从具体项目会话里摘下来的原话和提炼，作为证据 |
| `AGENTS.md` | 给 agent 的入口指针 |

`skills/rd-path/SKILL.md` 是第一版草稿。标了「暂定」的条目待改。

`captures/personal-agent-habits.md` 是 personal-agent 开题到实现前的完整摘录，含通道设计等项目决定。

`captures/personal-agent-push-gate.md` 是 personal-agent 仓库里另一份 `miguoliang-mode`：推送前跑规格条款检查。它依赖该项目的脚本，所以先作为项目工作流证据保存。

## 以后怎么加

1. 会话里纠正过 agent、或定下一条可复用的协作方式时，在 `captures/` 新增一条：原话、一句提炼、来源。
2. 若它说的是怎么和 agent 协作，而不是某个项目的产品决定，把它写进 `skills/miguoliang-mode/habits.md`。
3. 若它是研发主路径上的顺序或产出物合同，改 `skills/rd-path/`。
4. 若它是另一套要按步骤跑的流程，在 `skills/` 下新建一个 skill。

## 在其他项目里用

把本仓库的 skill 装到个人 skill 目录，其他项目才能读到。当前本机 `~/.cursor/skills/miguoliang-mode` 仍是旧副本，还没有链到这个仓库。确认仓库内容后，再换成指向这里的安装。
