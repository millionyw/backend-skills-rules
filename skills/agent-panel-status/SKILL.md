---
name: agent-panel-status
description: 更新桌面悬浮面板（Confirm Panel）中待确认事项的处理状态与结论。当用户答复了某个待确认事项、任务整体收尾要批量关闭、或用"处理了/忽略/稍后再说/已完成"这类说法时使用。
---

# 更新待确认事项的状态

## 这是什么

面板上每条事项都有状态。状态决定它是否还留在面板上、以及历史记录里怎么归类。

改状态时把**用户的处理结论**一并写进 `resolution`，这条记录就成了可回溯的决策日志——以后想知道"当时为什么这么做"，查这里。

## 路径约定（先看）

本技能用环境变量定位，避免写死本机路径：

- `$env:AGENT_PANEL_HOME` = 面板项目根目录（含 `target/release/cpanel.exe`）。本机已设为项目目录；换机器时由安装者设置。
- 若变量未设置，按本机的实际项目路径替换，或问用户。

## 命令

```
$env:AGENT_PANEL_HOME\target\release\cpanel.exe
```

（不存在则用 `$env:AGENT_PANEL_HOME\target\debug\cpanel.exe`）

## 状态语义

| 状态 | 含义 | 还在面板上吗 |
|---|---|---|
| `pending` | 新推出，用户还没看 | 是 |
| `acked` | 用户看到了，但还没决定 | 是（分数略降） |
| `deferred` | 用户说稍后，到点自动浮回来 | 到点前不显示 |
| `done` | 处理完了 | 否，进历史 |
| `dismissed` | 不需要处理，忽略掉 | 否，进历史 |

**`done` 和 `dismissed` 的区别要严格：**
- `done` = 这件事被处理了（重建了备库、改了配置、答复了问题）
- `dismissed` = 这件事不用处理（重复项、前提消失、用户不关心）

不要把没做的事标成 `done`。

## 常用操作

### 用户明确答复了

```powershell
& "...\cpanel.exe" status 12 --set done --resolution "确认重建，已于 18:20 完成，streaming 恢复"
```

### 用户只是看了一眼

```powershell
& "...\cpanel.exe" status 12 --set acked
```

### 用户说"回头再说"

```powershell
& "...\cpanel.exe" status 12 --set deferred --in 4h
```

`--in` 支持 `30m` / `4h` / `2d`，也可以直接给时间戳：

```powershell
& "...\cpanel.exe" status 12 --set deferred --not-before "2026-11-20 09:00"
```

### 用户说这条不用管

```powershell
& "...\cpanel.exe" status 15 --set dismissed --resolution "重复项，与 #12 同源"
```

### 任务整体收尾，一次关一批

一个任务推了多条事项，收尾时不用逐条关——按会话批量收敛：

```powershell
& "...\cpanel.exe" resolve-session "vpp-20261119" --set done
```

这只影响该会话下仍处于 `pending`/`acked`/`deferred` 的事项，已 done 的不动。

### 用户要求把某条钉在最上面

置顶不是状态，是独立的排序属性：

```powershell
& "...\cpanel.exe" pin 12          # 置顶
& "...\cpanel.exe" pin 12 --off    # 取消
```

置顶的排序分会被加上 1000，永远排第一。**只用于用户明确要求"这个放最上面"，不要自己判断着置顶。**

## resolution 怎么写

这是给未来的自己看的，写**结论和依据**，不要写"已处理"这种废话。

| 差 | 好 |
|---|---|
| 已处理 | 确认重建，18:20 完成，streaming 恢复，shared_buffers 调到 4G |
| 用户选了 A | 用户选方案 A（缩 TTL 到 14 天），代价是历史回查窗口从 30 天变 14 天 |
| 不需要 | 重复项，与 #12 同源，已合并到 #12 跟踪 |

长度控制在一两句话，细节留在你自己的日志/报告里。

## 什么时候不要用本技能

- 事项**内容**要改（标题、正文写错了）→ 这个工具不支持原地编辑。正确做法：`rm` 删掉旧的，重新 `add` 一条。
- 只是**优先级**变了 → 用 `agent-panel-assess`，不要改状态。

## 与其他技能的分工

- 新建事项 → `agent-panel-push`
- 重新评估重要性 → `agent-panel-assess`
