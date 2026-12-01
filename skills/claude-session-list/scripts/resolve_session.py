# -*- coding: utf-8 -*-
"""解析当前 Claude Code 会话 id（hook 主 + grep 兜底）。

用法:
  python resolve_session.py --cwd <当前工作目录> [--fingerprint <识别性文本>] [--max-age-sec 86400]

输出 (stdout, 每行 key=value，便于技能解析):
  method=hook|fingerprint|recent
  session_id=...
  transcript_path=...
找不到时输出 method=none，退出码 1。

逻辑:
1. hook 主路径: 读 session_map.json 里 cwd 匹配的最新条目,
   校验 transcript_path 的 jsonl mtime 距今 < max-age（死会话不认）。
2. fingerprint 兜底: 在 ~/.claude/projects/ 下找 cwd 对应的 slug 目录,
   对目录内 *.jsonl 做「json.dumps(指纹) 子串匹配」——指纹必须先做 JSON
   转义再匹配, 原文 grep 在 jsonl 里经常匹配不上（\\n、引号转义）。
3. recent 兜底: 无指纹时取该 slug 目录 mtime 最新的 jsonl（最弱判据，标注来源）。
"""
import argparse
import json
import os
import sys
import time

HOOKS_DIR = os.path.dirname(os.path.abspath(__file__))
MAP_PATH = os.path.join(HOOKS_DIR, "session_map.json")
PROJECTS_DIR = os.path.expanduser("~/.claude/projects")


def find_transcripts(sid: str):
    """按 id (支持前缀) 在 ~/.claude/projects/*/ 下定位 jsonl 文件列表。"""
    out = []
    if not os.path.isdir(PROJECTS_DIR):
        return out
    for d in os.listdir(PROJECTS_DIR):
        pdir = os.path.join(PROJECTS_DIR, d)
        if not os.path.isdir(pdir):
            continue
        for n in os.listdir(pdir):
            if n.endswith(".jsonl") and n[:-len(".jsonl")].startswith(sid):
                out.append(os.path.join(pdir, n))
    return out


def cwd_to_slug(cwd: str) -> str:
    """Claude Code 项目目录名规则: 全路径所有非字母数字字符(含 : \\ / . _ 空格)
    全部替换为 '-', 如 D:\\projects\\d3ems -> D--projects-d3ems。"""
    return "".join(ch if ch.isalnum() else "-" for ch in cwd)


def norm_cwd(path: str) -> str:
    """cwd 归一化: Windows 下 hook 写入 d:\\projects\\x(反斜杠/小写), 调用方可能传
    D:/projects/x 或 d:/projects/x —— 全等比较会误判未命中。统一转小写+正斜杠+去尾分隔符。"""
    p = (path or "").replace("\\", "/").strip().lower()
    return p.rstrip("/")


def find_by_hook(cwd: str, max_age_sec: float):
    try:
        with open(MAP_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return None
    now = time.time()
    target = norm_cwd(cwd)
    candidates = [e for e in data.get("entries", []) if norm_cwd(e.get("cwd", "")) == target]
    candidates.sort(key=lambda e: e.get("ts", 0))
    for entry in reversed(candidates):
        tp = entry.get("transcript_path", "")
        if tp and os.path.isfile(tp):
            if now - os.path.getmtime(tp) <= max_age_sec:
                return entry
    return None


def find_by_fingerprint(cwd: str, fingerprint: str):
    slug_dir = os.path.join(PROJECTS_DIR, cwd_to_slug(cwd))
    if not os.path.isdir(slug_dir):
        # slug 规则可能随版本变化，退化为全 projects 下模糊匹配
        hits = [d for d in os.listdir(PROJECTS_DIR)
                if cwd_to_slug(cwd).lower() in d.lower()]
        if not hits:
            return None, None
        slug_dir = os.path.join(PROJECTS_DIR, sorted(hits)[-1])
    # 本机实测: Claude Code 写 jsonl 时中文为原生 UTF-8(ensure_ascii=False),
    # 双引号转义为 \", 换行为 \n; 指纹须按同样形态转义后匹配。
    needle = json.dumps(fingerprint, ensure_ascii=False)[1:-1]  # 去 JSON 外层引号, 留转义形态
    best = None
    for name in os.listdir(slug_dir):
        if not name.endswith(".jsonl"):
            continue
        path = os.path.join(slug_dir, name)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except Exception:
            continue
        if needle in content:
            sid = name[:-len(".jsonl")]
            if best is None or os.path.getmtime(path) > best[2]:
                best = (sid, path, os.path.getmtime(path))
    if best:
        return {"session_id": best[0], "transcript_path": best[1]}, "fingerprint"
    return None, None


def find_by_recent(cwd: str):
    slug_dir = os.path.join(PROJECTS_DIR, cwd_to_slug(cwd))
    if not os.path.isdir(slug_dir):
        return None
    best, best_mtime = None, -1
    for name in os.listdir(slug_dir):
        if not name.endswith(".jsonl"):
            continue
        path = os.path.join(slug_dir, name)
        m = os.path.getmtime(path)
        if m > best_mtime:
            best, best_mtime = (name[:-len(".jsonl")], path), m
    if best:
        return {"session_id": best[0], "transcript_path": best[1]}
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cwd", required=True)
    ap.add_argument("--fingerprint", default="")
    ap.add_argument("--session-id", dest="session_id", default="",
                    help="上下文已注入的 session_id 时直传, 跳过 cwd 匹配 (最可靠)")
    ap.add_argument("--max-age-sec", type=float, default=86400)
    args = ap.parse_args()

    # 0) 直通路径: Agent 从上下文 <session_info> 拿到 id, 只需验证 jsonl 存在
    if args.session_id:
        matches = [p for p in find_transcripts(args.session_id)]
        if matches:
            print("method=direct")
            print(f"session_id={os.path.basename(matches[0])[:-len('.jsonl')]}")
            print(f"transcript_path={matches[0]}")
            return 0
        print("WARN: --session-id 未找到对应 jsonl, 降级继续解析")

    entry = find_by_hook(args.cwd, args.max_age_sec)
    if entry:
        print(f"method=hook")
        print(f"session_id={entry['session_id']}")
        print(f"transcript_path={entry.get('transcript_path', '')}")
        return 0

    if args.fingerprint:
        found, method = find_by_fingerprint(args.cwd, args.fingerprint)
        if found:
            print(f"method={method}")
            print(f"session_id={found['session_id']}")
            print(f"transcript_path={found['transcript_path']}")
            return 0

    recent = find_by_recent(args.cwd)
    if recent:
        print(f"method=recent")
        print(f"session_id={recent['session_id']}")
        print(f"transcript_path={recent['transcript_path']}")
        return 0

    print("method=none")
    return 1


if __name__ == "__main__":
    sys.exit(main())
