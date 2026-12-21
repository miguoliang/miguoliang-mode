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

`init` 会创建 `.rd-gate/state.json` 和默认文档目录 `docs/rd/`。把 `config.test_command` 改成这个项目真正的测试命令。默认是 `python3 -c pass`，只保证脚手架能跑通。

## 命令

| 命令 | 作用 |
| --- | --- |
| `init` | 写 `state.json` 和默认目录。已存在则拒绝，除非 `--force` |
| `status` | 打印当前阶段、门禁是否仍有效（当场重算文档哈希）、工单进度。`--json` 给编排器 |
| `approve <understanding\|design\|release>` | 记录人审，写入当前文档的 content / git 哈希。`--approver` 可选 |
| `check` | 对当前阶段做确定性检查，不改状态。`--json` 输出错误码列表 |
| `advance` | `check` 和所需门禁都通过后，推进到下一阶段或下一张工单 |
| `install-hooks` | 安装目标仓库的 `pre-commit` 和 `pre-push` |

公共参数：`--repo` 指向目标仓库根目录，默认当前目录。

退出码：`0` 成功；`1` 检查或推进失败；`2` 用法错误。

## 建议的人工顺序

```
python3 -m rd_gate approve understanding
python3 -m rd_gate advance          # → design

# 写完产品设计、规格、工单，交叉混检写入 CLEAN，提交并推到 main

python3 -m rd_gate approve design
python3 -m rd_gate advance          # → implement，当前票为第一张

# 每张票：红绿循环 → 独立审查 → advance
python3 -m rd_gate advance          # 下一张，或全部完成后 → verify

# 黑盒验证写入 ZERO_DEFECT
python3 -m rd_gate advance          # → release
python3 -m rd_gate approve release
python3 -m rd_gate advance          # → done
```

## Git hook

`install-hooks` 把钩子写进目标仓库的 `.git/hooks/`。钩子调用**安装时**的 Python 解释器和 `rd_gate` 路径，因此目标仓库不必自己装一份包。

- `pre-commit`：阶段为 `implement` / `verify` / `release` 时，暂存区改了产品设计、规格、工单则拒绝。
- `pre-push`：上述阶段推送前核对设计门禁哈希，并跑配置的测试命令。

每个 clone 要自己跑一次 `install-hooks`。不要用 `--no-verify` 绕过。
