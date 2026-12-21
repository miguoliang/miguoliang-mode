# miguoliang-mode

存放与 agent 协作的习惯和工作流，方便以后复用。

项目里的产品决定不放这里。那些留在对应项目仓库。

本仓库以 MIT 许可发布，见 [`LICENSE`](LICENSE)。

## 现在有什么

| 路径 | 作用 |
| --- | --- |
| [`skills/miguoliang-mode/SKILL.md`](skills/miguoliang-mode/SKILL.md) | 协作模式：想法检查、下达实现任务 |
| [`skills/miguoliang-mode/habits.md`](skills/miguoliang-mode/habits.md) | 站立习惯：混检、改文档、实现、停手、推送 |
| [`skills/rd-path/SKILL.md`](skills/rd-path/SKILL.md) | 从 idea 到产品的入口 |
| [`skills/rd-path/lock-flow.md`](skills/rd-path/lock-flow.md) | 五站主路径与三道人审门禁 |
| [`skills/rd-path/toolbox.md`](skills/rd-path/toolbox.md) | 按需工具箱：调研、原型、大决策地图等 |
| [`rd_gate/`](rd_gate/) | 本地硬门禁 CLI：`state.json`、门禁哈希、Git hook |
| [`captures/`](captures/) | 从具体项目会话里摘下来的原话和提炼，作为证据 |
| [`AGENTS.md`](AGENTS.md) | 给 agent 的入口指针 |
| [`.cursor/skills`](.cursor/skills) | 指向 `skills/`，本仓库打开时 Cursor 能读到这些 skill |

`captures/personal-agent-habits.md` 是 personal-agent 开题到实现前的完整摘录，含通道设计等项目决定。

`captures/personal-agent-push-gate.md` 是 personal-agent 仓库里另一份 `miguoliang-mode`：推送前跑规格条款检查。它依赖该项目的脚本，所以先作为项目工作流证据保存。跨项目的硬门禁用本仓库的 `rd_gate`。

## 以后怎么加

1. 会话里纠正过 agent、或定下一条可复用的协作方式时，在 `captures/` 新增一条：原话、一句提炼、来源。
2. 若它说的是怎么和 agent 协作，而不是某个项目的产品决定，把它写进 `skills/miguoliang-mode/habits.md`。
3. 若它是研发主路径上的顺序或产出物合同，改 `skills/rd-path/lock-flow.md`。
4. 若它是主路径之外的按需战术，改 `skills/rd-path/toolbox.md`。
5. 若它是另一套要按步骤跑的流程，在 `skills/` 下新建一个 skill。

## 在其他项目里用

把本仓库的 `skills/` 装到个人 skill 目录，或在目标项目里链到这里，其他项目才能读到。

硬门禁在目标项目仓库里初始化：

```
python3 -m rd_gate init --repo /path/to/project
python3 -m rd_gate install-hooks --repo /path/to/project
```

命令说明见 [`rd_gate/README.md`](rd_gate/README.md)。本仓库根目录需在 `PYTHONPATH` 里，或把 `rd_gate/` 拷进目标仓库后在目标仓库根目录执行同样的命令。

## 测试

```
python3 -m unittest discover -s tests -v
```
