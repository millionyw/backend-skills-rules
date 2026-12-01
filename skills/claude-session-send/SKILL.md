---
name: claude-session-send
description: 向选定的 Claude Code 会话（从 claude-session-list 的面板列表中选出）下发新指令并拿回执行结果，底层为 claude --resume <id> -p headless。触发词：在那个会话里继续、给 CC 会话发指令、接管会话执行、claude-session-send。
---

# 向选定 CC 会话下发指令（headless 恢复）

会话对象来自 `claude-session-list` 技能列出的面板待处理事项（面板事项的 `session_id` 字段即会话 id）。

## 命令

指令正文含引号/多行时，**先写临时文件再传**：

```bash
# 1) 正文写进 $TEMP\cc_instr.md（用文件写入工具）

# 2) 下发（session-id 支持 8 位前缀）
"C:/Users/Lenovo/.workbuddy/binaries/python/envs/default/Scripts/python.exe" \
  "C:/Users/Lenovo/.workbuddy/skills/claude-session-list/cc_session.py" send \
  --session-id "<面板列表中的 session 短 id>" \
  --instruction-file "$TEMP/cc_instr.md" \
  --timeout 600
```

简短指令可直接 `--instruction "只回复两个字: 收到"`。验证链路用 `--dry-run`（只打印解析出的 cwd 和命令，不执行）。

## 脚本内置的安全规则

| 规则 | 行为 |
|---|---|
| **双写警戒** | 目标 jsonl 5 分钟内活跃过 → 拒绝执行（exit 2），提示加 `--force`；确认该会话没在别的终端开着才能加 |
| **cwd 锁定** | 自动从 jsonl 解析会话原工作目录，在正确目录下执行 resume |
| **超时保护** | 默认 600s，超时杀进程并明确告知"指令可能已部分执行" |
| **权限模式** | 默认 `--permission-mode acceptEdits`；`--skip-permissions` 仅当用户明确说「全自动」时使用 |
| **前缀歧义** | 8 位前缀匹配到多个会话时直接报错列候选，不猜 |

## 输出

- 成功：`[cc_session] resume <短id> @ <cwd>` → 等待 → `[cc_session] done in Ns` + claude 的 stdout 全文（这就是执行结果，转述给用户）。
- exit=1：错误详情走 stderr（含 claude 的 stderr 尾部）。
- exit=2：双写警戒触发，需用户确认后 `--force`。

## 收尾动作

拿到结果后：
1. 向用户转述执行结果；
2. 对应面板事项用 `agent-panel-status` 置 done（结果一句话写进 resolution）；
3. 若执行暴露了新问题需要用户拍板，按 `agent-panel-push` 正常推送新事项。

## 已知边界

- headless 模式下权限请求由 `--permission-mode` 策略自动应答；真正需要人工批准的高危操作会被策略拦下并在结果里说明——此时改建议用户打开终端手动 `claude --resume <完整id>`。
- 指令执行期间 WorkBuddy 本调用是阻塞的，长任务调高 `--timeout` 并告知用户在等待。
