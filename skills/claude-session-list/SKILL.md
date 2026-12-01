---
name: claude-session-list
description: 列出桌面面板中「待处理且关联真实 Claude Code 会话(session_id)」的事项，按最新优先排序，供用户选择要接管的会话。触发词：列出面板会话、有哪些 CC 会话待处理、选择会话接管、claude-session-list。
---

# 列出面板中的 CC 会话（选择接管对象）

本技能只做一件事：把面板里 `status=pending` 且 `--session` 存的是**真实 Claude Code session id**（UUID 形态）的待确认事项列出来，最新优先。用户从中选定一个，再用 `claude-session-send` 技能向该会话下发指令。

## 命令

```bash
"C:/Users/Lenovo/.workbuddy/binaries/python/envs/default/Scripts/python.exe" \
  "C:/Users/Lenovo/.workbuddy/skills/claude-session-list/cc_session.py" list
```

可选：`--json`（结构化输出）、`--limit N`。

## 输出格式

```
面板待处理 CC 会话 1 项 (最新优先)
#300   [question] D3EMS · 修复奖励函数
      session=b9dd6cc4  score=58  source=claude-code  updated=2026-12-01 17:27:41
```

- `session=` 显示 8 位短 id，下发指令时直接用它（脚本支持前缀匹配，歧义时会报错并列出候选）。
- 面板事项里 `--session` 是「项目-日期」等字符串的**不算** CC 会话，会被自动过滤。
- 列表为空时如实告知"面板中暂无关联 CC 会话的待处理事项"。

## 与其他技能的分工

- 用户选定某个会话后要继续执行指令 → 用 `claude-session-send`
- 事项本身要改状态/打分 → 用 `agent-panel-status` / `agent-panel-assess`（本技能只读）
