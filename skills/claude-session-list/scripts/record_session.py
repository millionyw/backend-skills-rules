# -*- coding: utf-8 -*-
"""SessionStart hook: 记录 Claude Code 会话映射 (cwd -> session_id)。

Claude Code 在 SessionStart 时通过 stdin 传 JSON:
  { "session_id": "...", "transcript_path": "...", "cwd": "...", "hook_event_name": "SessionStart", ... }

写入 C:/Users/Lenovo/.claude/hooks/session_map.json:
  { "entries": [ {cwd, session_id, transcript_path, ts, source}, ... ] }
保留同 cwd 多条历史（并发会话场景），最新在最后。
"""
import json
import os
import sys
import time

MAP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session_map.json")


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0  # hook 失败不能阻塞会话启动

    session_id = payload.get("session_id")
    cwd = payload.get("cwd") or payload.get("project_dir") or ""
    transcript_path = payload.get("transcript_path") or ""
    if not session_id:
        return 0

    entry = {
        "cwd": cwd,
        "session_id": session_id,
        "transcript_path": transcript_path,
        "ts": time.time(),
        "source": payload.get("source", ""),  # startup | resume | clear
    }

    data = {"entries": []}
    try:
        with open(MAP_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data.get("entries"), list):
            data = {"entries": []}
    except Exception:
        pass

    # 同 cwd 只保留最近 5 条，防无限增长
    data["entries"] = [e for e in data["entries"] if e.get("cwd") != cwd][-4:]
    data["entries"].append(entry)

    tmp = MAP_PATH + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, MAP_PATH)
    except Exception:
        return 0

    # SessionStart hook 的 stdout 会被 CC 注入对话上下文:
    # 输出 hookSpecificOutput.additionalContext, 让 Agent 在会话内直接拿到
    # 自己的 session_id, panel push 时可 --session-id 直传, 无需 cwd 推断。
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": (
                f"<session_info>\n"
                f"session_id: {session_id}\n"
                f"transcript_path: {transcript_path}\n"
                f"面板推送/会话接管时请直接使用此 session_id。\n"
                f"</session_info>"
            ),
        }
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
