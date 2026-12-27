# rd_gate

本地硬门禁 CLI。纯 Python 3 标准库，无第三方依赖。在目标产品仓库里初始化 `state.json`，用文档哈希锁住人审门禁，用 Git hook 挡住实现阶段改三层设计文档。

流程正文在 [`skills/miguoliang-mode/lock-flow.md`](../skills/miguoliang-mode/lock-flow.md)。字段合同在 [PROTOCOL.md](PROTOCOL.md)。

## 在目标项目里用

本仓库根目录加入 `PYTHONPATH`，或把整个 `rd_gate/` 目录拷到目标仓库根目录。

```
# 本仓库作为工具来源
export PYTHONPATH=/path/to/miguoliang-mode:$PYTHONPATH

cd /path/to/project
python3 -m rd_gate init --repo .
python3 -m rd_gate install-hooks --repo .
```

不设 `PYTHONPATH` 时，可以直接跑模块文件：

```
python3 /path/to/miguoliang-mode/rd_gate/__main__.py --repo /path/to/project init
```

`init` 会创建 `.rd-gate/state.json` 和默认文档目录 `docs/rd/`。`config.test_command` 初始为空。理解和设计阶段可以还没有测试命令；进入实现前必须改成这个项目真正的测试命令。缺省或仍是 `python3 -c pass` 这类空转占位时，`check` / `advance` 会以 `TEST_COMMAND_MISSING` 或 `TEST_COMMAND_PLACEHOLDER` 拒绝进入实现。

## 命令

| 命令 | 作用 |
| --- | --- |
| `init` | 写 `state.json` 和默认目录。已存在则拒绝，除非 `--force` |
| `status` | 打印当前阶段、门禁是否仍有效（当场重算文档哈希）、工单进度。`--json` 输出机器可读状态 |
| `approve <understanding\|design\|release>` | 记录人审，写入当前文档的 content / git 哈希。`--approver` 可选。脚本无法分辨执行者是人还是 agent |
| `check` | 对当前阶段做确定性检查，不改状态。`--json` 输出错误码列表 |
| `advance` | `check` 和所需门禁都通过后，推进到下一阶段或下一张工单 |
| `install-hooks` | 把 `pre-commit` / `pre-push` 写入可提交的钩子目录，并设置 `git config core.hooksPath` |

公共参数：`--repo` 指向目标仓库根目录，默认当前目录。

退出码：`0` 成功；`1` 检查或推进失败；`2` 用法错误。

## 人审约定

`approve` 是协作约定，不是身份校验。本地脚本无法分辨命令是人跑的还是 agent 跑的。不要发明 PIN、TTY 或权限机制。

走到需要 `approve` 时，agent 必须停手，输出一段简短状态摘要，等待人明确确认。人确认之后才执行 `approve`。

## 建议的人工顺序

```
python3 -m rd_gate approve understanding
python3 -m rd_gate advance          # → design

# 写完产品设计、规格、工单，交叉混检写入 CLEAN，提交并推到 main
# 把 config.test_command 配成项目真正的测试命令

python3 -m rd_gate approve design
python3 -m rd_gate advance          # → implement，当前票为第一张

# 每张票：红绿循环 → 独立审查 → advance
python3 -m rd_gate advance          # 下一张，或全部完成后 → verify

# 黑盒验证写入 ZERO_DEFECT
python3 -m rd_gate advance          # → release
python3 -m rd_gate approve release
python3 -m rd_gate advance          # → done
```

`RD_GATE_CROSS_CHECK: CLEAN` 和 `RD_GATE_VERIFICATION: ZERO_DEFECT` 记录自检结果，不是独立证明。脚本只核对这些标记存在。

## Git hook

钩子脚本随仓库分发，不依赖每个 clone 往 `.git/hooks/` 里装一份机器相关路径。

本仓库提交了 [`githooks/pre-commit`](githooks/pre-commit) 和 [`githooks/pre-push`](githooks/pre-push)。目标项目启用方式：

```
python3 -m rd_gate install-hooks --repo .
```

- 若目标仓库已经有 `rd_gate/`（拷进来的），钩子写到 `rd_gate/githooks/`，并执行 `git config core.hooksPath rd_gate/githooks`。
- 否则拷到 `.githooks/`，并执行 `git config core.hooksPath .githooks`。把这个目录提交进仓库。

新 clone 再跑一次 `install-hooks`，或手动：

```
git config core.hooksPath rd_gate/githooks
# 或
git config core.hooksPath .githooks
```

`core.hooksPath` 是本地 git 配置，不会随 clone 自动带上。

- `pre-commit`：阶段为 `implement` / `verify` / `release` 时，暂存区改了产品设计、规格、工单则拒绝。
- `pre-push`：上述阶段推送前核对设计门禁哈希，并跑配置的测试命令。

不要用 `--no-verify` 绕过。
