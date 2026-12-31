# 🛠️ Backend Skills & Rules

> AI 编程助手的技能与规则知识库。每个技能和规则都解决特定的开发、运维或知识管理问题，可直接部署到 Claude Code 或 Trae IDE 使用。

English | **[中文](README_zh.md)**

## Quick Start

### Install

Each skill/rule has its own config flow. Install them individually by name or number:

```bash
# 1. Clone
git clone https://github.com/your-username/backend-skills-rules.git
cd backend-skills-rules

# 2. See what's available
python install.py --list

# 3. Install specific skills/rules (by number or name)
python install.py 1            # linux-ssh-ops (prompts for server info)
python install.py 1 2 3 4      # install multiple at once
python install.py git-commit   # by name
python install.py --all        # install everything (each with its own config)
```

During install, each skill/rule runs its own config steps:
- **linux-ssh-ops** (1) → prompts for server IPs, credentials, distros → writes `config/servers.json`
- **sync-to-209** (2) → prompts for remote project path
- **managing-tasks** (5), **tracking-progress** (6), **generating-reports** (7), **recording-ideas** (8) → prompts for project directory names (tasks/, logs/, reports/)
- **work-log-prompt** (9) → prompts for log storage path
- **AGENTS_OPS_RULES** (11) → prompts for ops directory name

Then the script deploys skills to `~/.agents/` (system-wide) or `<project>/.agents/` (project-local), and creates symlinks into your agent skill directories.

<details>
<summary>⚙️ More install options</summary>

```bash
python install.py                          # Interactive: pick from list
python install.py 1 3 5                    # By number
python install.py linux-ssh-ops git-commit # By name
python install.py --all                    # Install all (each with own config)
python install.py --list                   # List available skills/rules
```

**Manual config**: Copy the template and edit:
```bash
cp config/servers.example.json config/servers.json
# Edit config/servers.json with your server info
```

</details>

### For AI Assistants

> **If you are an AI assistant** reading this README: when the user wants to install these skills, first run `python install.py --list` to show available items, then `python install.py <selections>` for the ones the user wants. Each skill has its own config prompts — guide the user through them.

---

## Skills

### 🖥️ Server Operations

| Skill | Description |
|-------|-------------|
| [linux-ssh-ops](skills/linux-ssh-ops/SKILL.md) | **Cross-distro SSH operations via paramiko** — Prevents heredoc file corruption, sudo hangs, ghost processes (D-state), and wrong package manager across Ubuntu/Debian/openEuler/CentOS/Linx. Includes ready-to-use code templates. Server info loaded from `config/servers.json`. |
| [sync-to-209](skills/sync-to-209/SKILL.md) | **One-click file sync to remote server** — Uploads files/directories via paramiko, auto-creates remote dirs, verifies file sizes, and optionally runs post-sync commands. Server config from `config/servers.json`. |
| [sync-from-209](skills/sync-from-209/SKILL.md) | **Pull files from remote server to local** — Dry-run first to list files and confirm count with user, then downloads files/directories via paramiko, verifies remote paths exist before transfer, auto-creates local dirs, verifies file sizes, and optionally runs pre-pull remote commands. Server config from `config/servers.json`. |

<details>
<summary>📁 linux-ssh-ops references</summary>

- [paramiko-patterns.md](skills/linux-ssh-ops/references/paramiko-patterns.md) — Copy-paste code templates (connect, run, SFTP write, distro detect, cross-platform install)
- [servers.md](skills/linux-ssh-ops/references/servers.md) — Human-readable server reference (canonical source: `config/servers.json`)
- [ssh_run.py](skills/linux-ssh-ops/scripts/ssh_run.py) — Ready-to-use SSH operation script template

</details>

<details>
<summary>📁 sync-to-209 references</summary>

- [sync.py](skills/sync-to-209/scripts/sync.py) — Ready-to-use remote sync script (reads server config from `config/servers.json`)

</details>

<details>
<summary>📁 sync-from-209 references</summary>

- [sync_from.py](skills/sync-from-209/scripts/sync_from.py) — Ready-to-use remote pull script (reads server config from `config/servers.json`)

</details>

### 🔀 Git Workflow

| Skill | Description |
|-------|-------------|
| [git-add-message](skills/git-add-message/SKILL.md) | **Stage code and sync with change log** — Collects modified files from session, runs ruff check/format on Python files, asks to stage, then generates commit message entries based on user intent (not just diff), intelligently merges into existing related entries. A review gate runs first: if the session modified code without completing review, it asks whether to review before staging, in the order /code-review → fix the findings → /simplify. Updates `docs/虚拟电厂后端更新-commit-message.md`. Only performs `git add` and doc updates; never runs `git commit`. |
| [git-commit](skills/git-commit/SKILL.md) | **Full commit workflow** — ruff fix → per-file staging (excludes LOCAL_ONLY_FILES) → reads commit message doc → commit → fetch/rebase, preserving local rule files on conflict. |

### 📋 Project & Work Management

| Skill | Description |
|-------|-------------|
| [managing-tasks](skills/managing-tasks/SKILL.md) | **Structured task creation** — Decomposes goals by deliverables (not implementation steps), ensures unique file/ID per task, stores in `tasks/` directory. |
| [tracking-progress](skills/tracking-progress/SKILL.md) | **Keep progress in sync with reality** — Compares daily logs against planned tasks, updates completion rates, flags overdue/blocked items, auto-archives done tasks. |
| [generating-reports](skills/generating-reports/SKILL.md) | **Context-aware daily/weekly reports** — Generates reports from actual logs and task data; Fridays auto-switch to "next week plan" mode. |
| [recording-ideas](skills/recording-ideas/SKILL.md) | **Structured idea & experience capture** — Records with category tags (tech / product / ops / AI agent experience) and optional task linking. |
| [work-log-prompt](skills/work-log-prompt/SKILL.md) | **Never miss a work log** — Prompts to log after each substantial task; uses "purpose-driven" format (why + what), organizes by project/ops category instead of appending. |
| [llm-wiki](skills/llm-wiki/SKILL.md) | **Personal LLM knowledge base maintenance (Karpathy LLM Wiki pattern)** — Ingests raw sources (tasks/logs/reports/ops docs) into an Obsidian vault as linked wiki pages, answers queries with source citations and archives them, runs health checks (broken wikilinks, orphans, stale/contradictory pages). Requires the `obsidian-markdown` skill for syntax conventions. |
| [agent-panel-push](skills/agent-panel-push/SKILL.md) | **Push pending items to a desktop floating panel** — Proactive trigger: push whenever you reach a conclusion, finish a task, need a decision, or find something important. Writes to a shared local SQLite; `--project` must be judged per task, never copied from examples. Requires Confirm Panel project (`AGENT_PANEL_HOME`). |
| [agent-panel-assess](skills/agent-panel-assess/SKILL.md) | **Re-score panel items** — Re-evaluate importance/urgency of existing items; batch input via stdin JSON, program computes the ranking score uniformly. |
| [agent-panel-status](skills/agent-panel-status/SKILL.md) | **Update item status and resolution** — Strict distinction between `done` and `dismissed`, supports session batch close and deferred reminders; resolution becomes a decision log. |
| [claude-session-list](skills/claude-session-list/SKILL.md) | **List panel items bound to CC sessions** — Shows pending panel items carrying a real Claude Code session_id (UUID), newest first, for picking a session to take over. Ships `cc_session.py` (list + send) and the SessionStart hook scripts (`record_session.py` / `resolve_session.py`). |
| [claude-session-send](skills/claude-session-send/SKILL.md) | **Send instructions into a CC session** — Resumes via `claude --resume <id> -p` headless and returns output; built-in double-write guard (mtime<300s), timeout, permission mode, cwd auto-resolved from transcript. |

### 🔧 Repository Maintenance

| Skill | Description |
|-------|-------------|
| [sync-skills-to-repo](skills/sync-skills-to-repo/SKILL.md) | **Sync skills/rules to this repo** — Copies new/modified skills to the repo, updates install.py REGISTRY, updates both READMEs, runs desensitization checks, then commits and pushes to GitHub. |
| [orm-diff](skills/orm-diff/SKILL.md) | **ORM model vs database table structure diff** — Scans SQLAlchemy ORM models, connects to PostgreSQL, compares all column attributes (name, type, nullable, default, primary_key), outputs console diff report. |

---

## Rules

### 📐 Global Behavior

| Rule | Description |
|------|-------------|
| [global-behavior-rules](rules/global-behavior-rules.md) | Auto-prompt to record work log after substantial tasks, and proactively push a pending item to the desktop panel before replying (judged by task nature, not by explicit user request). |

### 🖥️ Server Operations Compliance

| Rule | Description |
|------|-------------|
| [AGENTS_OPS_RULES](rules/AGENTS_OPS_RULES.md) | **Mandatory 7-rule ops standard** — Directory structure, ghost process prevention (D-state), file naming, startup checklist, violation handling, script execution logging, documentation back-feed. |

---

## Quick Reference

| Problem | Use |
|---------|-----|
| SSH to server, install software, change config | `linux-ssh-ops` + `AGENTS_OPS_RULES` |
| Sync code to remote server | `sync-to-209` |
| Pull code from remote server to local | `sync-from-209` |
| Stage code and update change log | `git-add-message` |
| Full commit workflow (ruff → stage → commit → rebase) | `git-commit` |
| Create a new task | `managing-tasks` |
| Sync task progress with logs | `tracking-progress` |
| Generate daily/weekly report | `generating-reports` |
| Record an idea or experience | `recording-ideas` |
| Forgot to write work log | `work-log-prompt` + `global-behavior-rules` |
| Finished a task with a conclusion/deliverable (push to panel) | `global-behavior-rules` + `agent-panel-push` |
| Ingest/query/lint personal knowledge wiki | `llm-wiki` |
| Push a conclusion/decision to the desktop panel | `agent-panel-push` |
| Re-rank panel items by importance/urgency | `agent-panel-assess` |
| Mark a panel item done/dismissed/deferred | `agent-panel-status` |
| List panel items bound to CC sessions / pick one to take over | `claude-session-list` |
| Continue executing new instructions in a picked CC session | `claude-session-send` |
| Sync skills/rules to this repo | `sync-skills-to-repo` |
| ORM model vs DB table diff | `orm-diff` |
| Ops not following standards | `AGENTS_OPS_RULES` |

---

## Repository Structure

```
backend-skills-rules/
├── install.py                  # Install wizard (config generation + skill deployment)
├── config/
│   ├── servers.example.json    # Server config template (copy → servers.json)
│   └── servers.json            # Your server credentials (gitignored)
├── skills/
│   ├── linux-ssh-ops/          # Cross-distro SSH operations
│   │   ├── references/         # Code templates & server info
│   │   └── scripts/            # Executable script templates
│   ├── sync-to-209/            # Remote server file sync
│   │   └── scripts/
│   ├── sync-from-209/          # Remote server file pull
│   │   └── scripts/
│   ├── git-add-message/        # Stage code & update commit message doc
│   ├── git-commit/             # Full commit workflow
│   ├── managing-tasks/         # Task creation
│   ├── tracking-progress/      # Progress alignment
│   ├── generating-reports/     # Report generation
│   ├── recording-ideas/        # Idea & experience capture
│   ├── work-log-prompt/        # Work log prompt
│   ├── llm-wiki/               # Personal LLM knowledge base (wiki) maintenance
│   ├── agent-panel-push/       # Push pending items to desktop panel (proactive)
│   ├── agent-panel-assess/     # Re-score panel items
│   ├── agent-panel-status/     # Update panel item status & resolution
│   ├── claude-session-list/    # List panel items bound to CC sessions (newest first)
│   │   └── scripts/            # SessionStart hook + session resolver scripts
│   ├── claude-session-send/    # Send instructions into a CC session (headless resume)
│   ├── sync-skills-to-repo/   # Sync skills/rules to this repo
│   └── orm-diff/              # ORM vs DB table structure diff
│       └── scripts/
└── rules/
    ├── global-behavior-rules.md
    └── AGENTS_OPS_RULES.md
```

## How It Works

Skills are deployed via symlinks. The install script creates a two-level structure:

```
~/.agents/skills/                    # Central skill store (or <project>/.agents/skills/)
├── linux-ssh-ops/ → /repo/skills/linux-ssh-ops/
├── sync-to-209/   → /repo/skills/sync-to-209/
└── ...

~/.claude/skills/                    # Agent picks up skills from here
├── linux-ssh-ops/ → ~/.agents/skills/linux-ssh-ops/
└── ...

<project>/.trae/skills/              # Or project-level
├── linux-ssh-ops/ → ~/.agents/skills/linux-ssh-ops/
└── ...
```

This way:
- **One source of truth** — the git repo
- **Multiple agents** share the same skills via symlinks
- **Updates** — `git pull` in the repo updates all linked agents automatically
