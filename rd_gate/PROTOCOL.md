# `state.json` protocol

Version **1**. File path in a target repo: `.rd-gate/state.json`.

可以只读这份文件来看当前进度：`stage`、`current_ticket_id`、工单队列、三道门禁是否仍然有效。推进状态用 CLI 的 `advance` / `approve`，不要手改哈希字段。不要另加一层编排器。

## Schema

```json
{
  "version": 1,
  "stage": "understanding",
  "config": {
    "docs": {
      "understanding": "docs/rd/understanding.md",
      "product_design": "docs/rd/product-design.md",
      "spec": "docs/rd/spec.md",
      "tickets": "docs/rd/tickets",
      "cross_check": "docs/rd/cross-check.md",
      "verification": "docs/rd/verification.md"
    },
    "test_command": [],
    "main_branch": "main"
  },
  "tickets": [
    {
      "id": "T-001",
      "title": "T-001 主路径",
      "path": "docs/rd/tickets/T-001.md",
      "spec_ids": ["SPEC-001"],
      "status": "pending"
    }
  ],
  "current_ticket_id": null,
  "gates": {
    "understanding": {
      "approved": false,
      "approved_at": null,
      "approver": null,
      "docs": {}
    },
    "design": { "approved": false, "approved_at": null, "approver": null, "docs": {} },
    "release": { "approved": false, "approved_at": null, "approver": null, "docs": {} }
  }
}
```

## Stages

`understanding` → `design` → `implement` → `verify` → `release` → `done`

`advance` 只在 `check` 和所需门禁都通过时改 `stage`。实现站的 `advance` 先把当前票标 `done`，再取下一张；没有未完成票才进入 `verify`。

工单 `status`：`pending` | `in_progress` | `done`。

`config.test_command` 必须是字符串数组。`init` 时为空。理解和设计可以还没有测试命令；从 `design` 进入 `implement` 之前必须配成这个项目真正的测试命令。下列情况视为未配置，拒绝进入实现：

- 缺省或空数组 → `TEST_COMMAND_MISSING`
- 不是字符串数组 → `TEST_COMMAND_INVALID`
- 仍是 `["python3", "-c", "pass"]` 或 `["python", "-c", "pass"]` → `TEST_COMMAND_PLACEHOLDER`

实现 / 验证 / 发布阶段会实际执行该命令。

## Gates and hashes

| Gate | 人审门禁 | 绑定的文档 |
| --- | --- | --- |
| `understanding` | 确认共同理解 | `docs.understanding` |
| `design` | 放行进入实现 | `docs.product_design`、`docs.spec`、`docs.tickets` |
| `release` | 确认发布 | `docs.product_design`、`docs.spec` |

每个被绑定路径存：

```json
{
  "path": "docs/rd/spec.md",
  "kind": "file",
  "content_sha256": "<sha256 hex of file bytes>",
  "git_sha": "<git hash-object blob sha or null>"
}
```

目录（工单目录）的 `content_sha256` 是「相对路径 + NUL + 文件 content sha256」按路径排序后的树哈希，并附 `files` 便于指出哪张票被改。

事后任一绑定文档的内容哈希（或同时存在的 git blob 哈希）对不上，该门禁视为 `invalid`，必须重跑 `approve`。

`approve` 无法分辨执行者是人还是 agent。人审是协作约定：agent 走到 `approve` 必须停手、给出状态摘要、等人明确确认。不要发明 PIN、TTY 或权限机制。

## Markers

交叉混检文档须含一行：

```
RD_GATE_CROSS_CHECK: CLEAN
```

验证文档须含一行：

```
RD_GATE_VERIFICATION: ZERO_DEFECT
```

这两行记录自检结果，不是独立证明。脚本只核对此标记存在，不要求引用审查记录。

## Spec and ticket IDs

规格正文里的条款 ID 必须能被 `\bSPEC-\d+\b` 匹配，例如 `SPEC-001`。

工单文件名或正文须有 `\bT-\d+\b`，并显式写出覆盖的 `SPEC-*`。进入实现时 CLI 把工单目录快照进 `tickets`。
