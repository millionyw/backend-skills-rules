# -*- coding: utf-8 -*-
"""Claude Code 面板会话管理 CLI（配合 agent-panel 与 claude-session-list/send 技能）。

子命令:
  list  -- 列出面板中「待处理(status=pending)且带真实 CC session_id(UUID)」的事项,
           按 updated_at 最新优先; 用户从中选定一个会话。
  send  -- 向选定会话下发指令: claude --resume <id> -p "<指令>", headless 拿回结果。
           正文经临时文件/参数传递, 禁拼 shell 字符串; 支持 --dry-run 只打印命令。

用法:
  python cc_session.py list [--json] [--limit N]
  python cc_session.py send --session-id <uuid或8位前缀> --instruction "..." \
      [--instruction-file path] [--timeout 600] [--permission-mode acceptEdits] \
      [--skip-permissions] [--dry-run]
"""
import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time

PANEL_DB = os.path.join(os.path.expanduser("~"), ".agent-panel", "panel.db")
PROJECTS_DIR = os.path.join(os.path.expanduser("~"), ".claude", "projects")
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def cmd_list(args) -> int:
    if not os.path.isfile(PANEL_DB):
        print("panel db not found:", PANEL_DB)
        return 1
    db = sqlite3.connect(PANEL_DB)
    rows = db.execute(
        "select id, project, title, kind, score, session_id, source, created_at, updated_at "
        "from items where status='pending' and session_id is not null order by updated_at desc"
    ).fetchall()
    db.close()

    # 只保留真实 CC session id (UUID 形态); 「项目-日期」等字符串标识不算会话
    items = [r for r in rows if UUID_RE.match(r[5] or "")]
    if args.limit:
        items = items[: args.limit]

    if args.json:
        keys = ["panel_id", "project", "title", "kind", "score",
                "session_id", "source", "created_at", "updated_at"]
        print(json.dumps([dict(zip(keys, r)) for r in items], ensure_ascii=False, indent=1))
        return 0

    if not items:
        print("面板中暂无关联 CC 会话的待处理事项")
        return 0
    print(f"面板待处理 CC 会话 {len(items)} 项 (最新优先)")
    print("-" * 100)
    for r in items:
        pid, project, title, kind, score, sid, source, created, updated = r
        title = (title or "")[:40]
        print(f"#{pid:<5} [{kind:<8}] {project} · {title}")
        print(f"      session={sid[:8]}  score={score:.0f}  source={source}  updated={updated}")
    return 0


def find_transcript(sid: str):
    """按 session_id (支持 8 位前缀) 在 ~/.claude/projects/*/ 下定位 jsonl。"""
    matches = []
    if not os.path.isdir(PROJECTS_DIR):
        return matches
    for d in os.listdir(PROJECTS_DIR):
        pdir = os.path.join(PROJECTS_DIR, d)
        if not os.path.isdir(pdir):
            continue
        for n in os.listdir(pdir):
            if n.endswith(".jsonl") and n[:-len(".jsonl")].startswith(sid):
                matches.append(os.path.join(pdir, n))
    return matches


def transcript_cwd(path: str):
    """从 jsonl 前 10 行里取 cwd 字段。"""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f):
                if i >= 10:
                    break
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("cwd"):
                    return d["cwd"]
    except Exception:
        pass
    return None


def cmd_send(args) -> int:
    matches = find_transcript(args.session_id)
    if len(matches) == 0:
        print(f"ERROR: 找不到会话 {args.session_id} 的 jsonl")
        return 1
    if len(matches) > 1:
        print(f"ERROR: 前缀 {args.session_id} 匹配到 {len(matches)} 个会话, 请给完整 id:")
        for m in matches:
            print("  ", m)
        return 1
    transcript = matches[0]
    full_sid = os.path.basename(transcript)[:-len(".jsonl")]
    cwd = transcript_cwd(transcript) or os.getcwd()

    instruction = args.instruction or ""
    if args.instruction_file:
        with open(args.instruction_file, "r", encoding="utf-8") as f:
            instruction = f.read().strip()
    if not instruction:
        print("ERROR: 需要 --instruction 或 --instruction-file")
        return 1

    claude = shutil.which("claude")
    if not claude:
        print("ERROR: claude CLI 不在 PATH 中")
        return 1

    cmd = [claude, "--resume", full_sid, "-p", instruction]
    if args.skip_permissions:
        cmd.append("--dangerously-skip-permissions")
    else:
        cmd += ["--permission-mode", args.permission_mode]

    if args.dry_run:
        print(f"cwd={cwd}")
        print(" ".join(cmd[:6]) + f' "<instruction {len(instruction)} chars>"')
        return 0

    # 双写警戒: 会话 5 分钟内活跃过则要求 --force
    if not args.force and time.time() - os.path.getmtime(transcript) < 300:
        print("WARN: 该会话 5 分钟内活跃过(可能正在别的终端运行), 双写有风险。")
        print("确认无人使用后加 --force 重发。")
        return 2

    print(f"[cc_session] resume {full_sid[:8]} @ {cwd}, timeout={args.timeout}s")
    try:
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=args.timeout)
        dt = time.time() - t0
        if proc.returncode != 0:
            print(f"ERROR: claude exit={proc.returncode} ({dt:.0f}s)")
            print(proc.stderr[-2000:])
            return 1
        print(f"[cc_session] done in {dt:.0f}s, output:")
        print("-" * 60)
        print(proc.stdout)
        return 0
    except subprocess.TimeoutExpired:
        print(f"ERROR: 超时 {args.timeout}s, 进程已终止。会话指令可能已部分执行, 建议先查看该会话状态。")
        return 1


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("list")
    p1.add_argument("--json", action="store_true")
    p1.add_argument("--limit", type=int, default=0)
    p1.set_defaults(func=cmd_list)

    p2 = sub.add_parser("send")
    p2.add_argument("--session-id", required=True)
    p2.add_argument("--instruction", default="")
    p2.add_argument("--instruction-file", default="")
    p2.add_argument("--timeout", type=int, default=600)
    p2.add_argument("--permission-mode", default="acceptEdits",
                    choices=["acceptEdits", "default", "plan", "bypassPermissions"])
    p2.add_argument("--skip-permissions", action="store_true")
    p2.add_argument("--force", action="store_true")
    p2.add_argument("--dry-run", action="store_true")
    p2.set_defaults(func=cmd_send)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
