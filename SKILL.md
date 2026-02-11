---
name: claude-analyst
description: Research and analysis tool with persistent Claude Code CLI sessions. Use for market research, technology investigation, product comparison, or trend analysis requiring continuous conversation context. Manages local sessions with automatic resume capability.
---

# Claude Analyst - 本地 Claude Code 研究会话管理

使用**本地 Claude Code CLI** 创建和管理持久化的研究分析会话，支持上下文连续性和会话恢复。

## ⚠️ 核心说明

**此 skill 直接调用本地 Claude Code CLI，不通过 OpenClaw agent 系统：**

1. **直接调用本地工具**：使用 `/opt/homebrew/bin/claude` 命令行工具
2. **本地 session 持久化**：session 存储在 `~/.claude/session-env/` 和 `~/.claude.json`
3. **无需云端 API**：完全基于本地 Claude Code CLI（云端 API 调用由 Claude Code 本身控制）
4. **会话恢复**：使用 `--resume` 参数复用 session，保持上下文连续性

---

## 快速开始

### 前置条件检查

在使用此 skill 之前，运行环境检查：

```bash
./scripts/analyst check-env
```

这会检查：
- ✅ Claude Code CLI 是否安装
- ✅ `jq` 工具是否安装
- ✅ Claude Code 是否可以正常运行
- ✅ 目录权限是否正常

### 初始化分析会话

```bash
# 1. 创建分析会话
./scripts/analyst init <分析标签>

# 示例
./scripts/analyst init performance-investigation
./scripts/analyst init ai-painting-research
```

这会创建：
- `.analyst` - 会话元数据标记文件
- `ANALYST.md` - 研究发现和上下文文件

### 运行分析

```bash
# 2. 发送研究问题给 Claude Code
./scripts/analyst run "你的研究问题"

# 示例
./scripts/analyst run "分析 AI 绘图工具的生态系统"
./scripts/analyst run "比较 Stable Diffusion 和 Midjourney 的技术差异"
```

**`analyst run` 会自动：**
- 检查是否存在现有 session
- 如果存在，使用 `--resume` 恢复会话
- 如果不存在，创建新会话
- 自动捕获并保存 session ID 到 `.analyst`
- 显示 Claude Code 的响应结果
- **启用沙盒模式，限制文件访问到当前目录及其子目录**

### 真正的 OS 级别沙盒

**默认配置：**

| 功能 | 默认值 | 说明 |
|------|---------|------|
| **沙盒模式** | 启用 (`SANDBOX_MODE=true`) | 使用 OS 级别隔离（非软限制） |

**沙盒如何工作：**

1. **自动配置文件**：在项目目录创建 `.claude/settings.local.json`
   ```json
   {
     "sandbox": {
       "enabled": true,
       "autoAllowBashIfSandboxed": true
     }
   }
   ```
2. **OS 级别隔离**：
   - ✅ **macOS**: 使用 Seatbelt 框架
   - ✅ **Linux/WSL2**: 使用 bubblewrap 容器
3. **文件系统默认行为**：
   - ✅ 读写：当前目录及其子目录（自动限制）
   - ❌ 禁止：访问当前目录外的文件
   - ❌ 禁止：修改系统文件（如 `/etc/`、`/usr/`、`~/.ssh/` 等）
4. **网络默认行为**：
   - ❌ 阻止：访问未允许的域名
   - ✅ 允许：无（默认阻止所有网络访问）

**这是什么沙盒？**

这是**真正的沙盒**，不是"软限制"或系统提示：
- ✅ OS 级别的强制隔离（Seatbelt / bubblewrap）
- ✅ 文件系统访问在内核/操作系统层面被限制
- ✅ 网络访问被代理服务器控制
- ✅ 所有子进程继承相同的安全边界
- ✅ 无需 `--allow-dangerously-skip-permissions`

**权限模式：**

由于 `autoAllowBashIfSandboxed: true`：
- ✅ 沙盒内的 Bash 命令**自动批准**，无需用户确认
- ✅ 减少授权提示疲劳
- ✅ 提高研究效率
- ⚠️ 仍然受文件系统/网络限制约束

**配置文件：**

首次运行时，自动创建 `.claude/settings.local.json`：

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "sandbox": {
    "enabled": true,
    "autoAllowBashIfSandboxed": true
  }
}
```

**高级配置（可选）：**

如需自定义沙盒行为，可以手动编辑 `.claude/settings.local.json`：

```json
{
  "sandbox": {
    "enabled": true,
    "autoAllowBashIfSandboxed": true,
    "excludedCommands": ["docker"],
    "network": {
      "allowedDomains": ["github.com", "*.npmjs.org"],
      "allowLocalBinding": true
    }
  }
}
```

**禁用沙盒：**

```bash
# 禁用沙盒模式（不推荐）
SANDBOX_MODE=false ./scripts/run-analyst.sh "你的问题"
```

**安全性说明：**

这是**真正的沙盒**，系统级强制隔离：
- ✅ 文件系统访问在 OS 层面被阻止（如果违反限制）
- ✅ 网络访问被代理服务器控制
- ✅ 尝试访问沙盒外资源时会被立即阻止并通知
- ✅ 即使通过 prompt injection 也无法绕过限制

**前提条件：**

- **macOS**: 开箱即用（使用 Seatbelt）
- **Linux/WSL2**: 需要安装依赖
  ```bash
  sudo apt-get install bubblewrap socat  # Ubuntu/Debian
  sudo dnf install bubblewrap socat  # Fedora
  ```

### 查看和管理

```bash
# 查看会话状态
./scripts/analyst status

# 查看已记录的研究发现
./scripts/analyst findings
```

---

## 使用示例

### 完整工作流示例

```bash
# 1. 进入项目目录
cd /path/to/your/project

# 2. 初始化分析会话
./scripts/analyst init ai-painting-tools

# 3. 第一个研究问题（创建新 session）
./scripts/analyst run "探索 AI 绘图工具的生态系统，列出主要工具和特点"

# 4. 深入研究（自动恢复 session）
./scripts/analyst run "深入研究 Stable Diffusion 的技术架构和训练流程"

# 5. 对比分析（context 保留）
./scripts/analyst run "对比 Midjourney 和 Stable Diffusion 的定价策略"

# 6. 查看会话状态
./scripts/analyst status

# 7. 手动更新 ANALYST.md 记录重要发现
vim ANALYST.md
```

### 输出示例

```bash
$ ./scripts/analyst run "研究 AI 绘图工具的生态系统"

✓ Creating new session

=== Running Analysis ===
Label:    ai-painting-tools
Question: 研究 AI 绘图工具的生态系统

--- Claude Code Response ---

## AI 绘图工具生态系统

### 主要工具
1. **Stable Diffusion** - 开源模型，可本地部署
2. **Midjourney** - 商业服务，高质量艺术风格
3. **DALL-E 3** - OpenAI 产品，易用性强
...

--- Session Info ---
Session ID: f081648d-3bf3-4576-9a57-b8abfc93385d
Project: /path/to/your/project

✓ Captured session_id: f081648d-3bf3-4576-9a57-b8abfc93385d
✓ Updated .analyst file
```

---

## 会话管理机制

### Session ID 的获取和保存

1. **首次调用**：创建新会话，session ID 由 Claude Code 自动生成
2. **Session ID 提取**：从以下位置提取（按优先级）：
   - JSON 输出的 `sessionId` 或 `meta.sessionId` 字段
   - `~/.claude.json` 中该项目的 `lastSessionId`
3. **保存到 .analyst**：session ID 保存到 `.analyst` 文件中，供后续恢复使用

### 会话恢复

**使用 `--resume` 参数恢复会话：**

```bash
# 错误的方式（用于创建新会话时指定 ID）
claude -p "question" --session-id <uuid>

# 正确的方式（恢复现有会话）
claude -p "question" --resume <session-id>
```

**为什么不用 `--session-id`？**
- `--session-id` 用于创建新会话时指定自定义 ID
- 如果 ID 已存在，会报错 "already in use"
- `--resume` 才是恢复现有会话的正确参数

---

## 文件结构

### .analyst 文件

会话元数据标记文件，格式如下：

```bash
# Claude Analyst Session Metadata
analysis_label=performance-investigation
created_at=2026-02-10T10:00:00Z
last_activity=2026-02-10T12:30:00Z
session_id=f081648d-3bf3-4576-9a57-b8abfc93385d
findings_count=5
```

**字段说明：**
- `analysis_label` - 分析的语义标签
- `created_at` - 会话创建时间（UTC）
- `last_activity` - 最后一次活动时间（UTC）
- `session_id` - Claude Code session ID（可选，首次调用后填充）
- `findings_count` - 已记录的发现数量

### ANALYST.md 文件

研究发现和上下文文件，结构如下：

```markdown
# Analysis: ai-painting-tools

## Goals
[描述你想通过这个分析达成什么目标]

## Context
[提供相关背景信息：项目限制、假设条件等]

## Findings

### 2026-02-10 - Stable Diffusion 生态分析
- **主题**: 开源 AI 绘图工具
- **发现**: Stable Diffusion 拥有最大的开源社区
- **证据**: GitHub stars > 100k，多个衍生项目
- **影响**: 适合需要自定义部署的场景

## Questions Asked
1. [Date] - <Question>
   Answer: [简要总结]

## Recommendations
[基于发现的可操作建议]

## Next Steps
[后续调研方向]
```

---

## 脚本说明

### check-env.sh - 环境检查

检查系统环境是否满足运行要求：

```bash
./scripts/check-env.sh
```

**检查项目：**
- Claude Code CLI 是否安装（`/opt/homebrew/bin/claude`）
- `jq` 工具是否安装（用于 JSON 解析）
- Claude Code 是否可以正常执行
- 当前目录是否可写
- `.analyst` 文件格式是否正确（如果存在）

**示例输出：**
```
=== Claude Analyst Environment Check ===

✓ Claude Code CLI: /opt/homebrew/bin/claude (v2.1.29)
✓ jq tool: /usr/local/bin/jq (v1.7)
✓ Claude Code executable
✓ Current directory writable
✓ .analyst file valid (if exists)

Environment is ready! ✓
```

### create-analyst.sh - 初始化会话

创建新的分析会话：

```bash
./scripts/create-analyst.sh <分析标签>
```

**功能：**
- 创建 `.analyst` 标记文件
- 创建 `ANALYST.md` 模板
- 验证标签格式（字母、数字、连字符、下划线）
- 如果 `.analyst` 已存在，会询问是否覆盖

### run-analyst.sh - 运行分析

**核心脚本**，用于发送研究问题并管理会话：

```bash
./scripts/run-analyst.sh "你的研究问题"
```

**工作流程：**
1. 检查环境（调用 `check-env.sh`）
2. 读取 `.analyst` 文件
3. 检查是否有现有 `session_id`
4. 如果有，使用 `--resume` 恢复会话
5. 如果没有，创建新会话
6. 调用本地 Claude Code CLI
7. 从输出或 `~/.claude.json` 提取 session ID
8. 更新 `.analyst` 文件
9. 显示结果和会话信息

**技术细节：**
```bash
# 创建新会话
claude -p "${QUESTION}" --output-format json

# 恢复现有会话
claude -p "${QUESTION}" --resume "${SESSION_ID}" --output-format json

# 提取 session ID
SESSION_ID=$(jq -r '.sessionId // .meta.sessionId // empty' output.json)
if [ -z "$SESSION_ID" ]; then
    SESSION_ID=$(jq -r ".projects[\"${CURRENT_DIR}\"].lastSessionId // empty" ~/.claude.json)
fi
```

### manage-analyst.sh - 管理会话

查看会话状态和管理信息：

```bash
# 查看会话状态
./scripts/manage-analyst.sh -s

# 查看研究发现
./scripts/manage-analyst.sh -f

# 显示帮助
./scripts/manage-analyst.sh -h
```

**功能：**
- 显示会话元数据（标签、创建时间、session ID）
- 显示 ANALYST.md 文件状态
- 列出已记录的研究发现
- 更新活动时间戳

---

## 工作目录说明

### ⚠️ 重要：所有操作在当前目录

此 skill **不在**特定工作空间中操作，而是：

**始终在你调用脚本的目录中工作！**

```bash
# 错误示例 - 没有指定目录
./analyst run "研究 AI 绘图工具"
# -> 会在调用脚本的目录中创建文件

# 正确示例 - 先进入目标目录
cd /path/to/your/project
./scripts/analyst init ai-painting-tools
./scripts/analyst run "研究 AI 绘图工具"
# -> 会在当前目录中创建 .analyst 和 ANALYST.md
```

### 目录独立性

**每个研究项目都是独立的：**

```
/path/to/projects/
├── ai-painting-tools/      ← 项目 1
│   ├── .analyst            ← 独立的会话元数据
│   ├── ANALYST.md          ← 独立的研究发现
│   └── .claude/
│       └── settings.local.json
├── security-audit/         ← 项目 2
│   ├── .analyst            ← 独立的会话元数据
│   ├── ANALYST.md          ← 独立的研究发现
│   └── .claude/
│       └── settings.local.json
└── market-research/        ← 项目 3
    ├── .analyst            ← 独立的会话元数据
    ├── ANALYST.md          ← 独立的研究发现
    └── .claude/
        └── settings.local.json
```

**好处：**
- ✅ 每个项目有自己的分析上下文
- ✅ Session 隔离，不会互相干扰
- ✅ 可以对不同的研究主题使用不同的项目目录
- ✅ 文件可以提交到 Git，跟踪研究进展

---

## 研究类型示例

### 市场和竞争分析

```bash
cd /path/to/your/project
./scripts/analyst init cloud-infrastructure

./scripts/analyst run "研究云基础设施市场的主要玩家"
./scripts/analyst run "对比 AWS、Azure、GCP 的定价策略"
./scripts/analyst run "分析云原生技术的发展趋势"
```

### 技术趋势调查

```bash
cd /path/to/your/project
./scripts/analyst init llm-ecosystem

./scripts/analyst run "调研大语言模型的最新技术进展"
./scripts/analyst run "分析开源 LLM 项目的现状"
./scripts/analyst run "预测未来 1-2 年的 LLM 发展方向"
```

### 产品对比研究

```bash
cd /path/to/your/project
./scripts/analyst init code-editors

./scripts/analyst run "对比主流代码编辑器的功能和特点"
./scripts/analyst run "分析 VS Code、Cursor、Windsurf 的差异"
./scripts/analyst run "评估不同编辑器对 AI 集成的支持"
```

### 用户需求调研

```bash
cd /path/to/your/project
./scripts/analyst init developer-tools

./scripts/analyst run "调研开发者对 AI 编程工具的需求"
./scripts/analyst run "分析不同技术栈开发者的痛点"
./scripts/analyst run "总结开发者工具选型的关键因素"
```

---

## ⚠️ 重要限制

### ❌ 不适用场景

此 skill **不适合**以下场景：

1. **代码开发任务** - 使用 `claude-project-init` skill
2. **代码审查和分析** - 使用专门的分析工具或 Claude Code 的审查模式
3. **实际代码修改** - 此 skill 只用于研究和分析，不执行代码变更
4. **需要实时交互的任务** - 此 skill 是批处理模式（`-p`）

### ✅ 适用场景

此 skill **适合**以下场景：

1. **市场研究和竞争分析**
2. **技术趋势调研**
3. **产品/服务对比**
4. **用户需求分析**
5. **商业模式研究**
6. **行业报告撰写**
7. **假设验证**

---

## 常见问题

### Q1: 为什么 session ID 总是为空？

**原因：**
- 首次调用时，JSON 输出可能不包含 session ID
- 需要检查 `~/.claude.json` 的 `projects["<路径>"].lastSessionId`

**解决方法：**
```bash
# 手动查看项目中最后使用的 session
cat ~/.claude.json | jq -r '.projects["/path/to/project"].lastSessionId'
```

### Q2: 如何确认 session 真的恢复了？

**方法 1：查看上下文是否保留**
```bash
# 第一次提问
./scripts/run-analyst.sh "研究 AI 绘图工具"

# 第二次提问（应该记住上下文）
./scripts/run-analyst.sh "其中 Stable Diffusion 的优势是什么？"
# 如果 Claude Code 能理解"其中"指的是 AI 绘图工具，说明 session 恢复成功
```

**方法 2：检查 session ID 是否一致**
```bash
# 查看 .analyst 中的 session_id
cat .analyst | grep session_id
```

### Q3: 如何查看所有历史会话？

```bash
# 列出所有 session 目录
ls ~/.claude/session-env/

# 查看会话详情
ls -lh ~/.claude/session-env/<session-id>/
```

### Q4: 如何删除一个研究项目？

```bash
# 直接删除项目目录即可（或保留 .analyst 和 ANALYST.md）
rm -rf /path/to/old-project/

# 或者只移除分析文件，保留项目内容
rm /path/to/project/.analyst
rm /path/to/project/ANALYST.md
```

### Q5: 可以在多个终端同时使用同一个 session 吗？

**不可以**。Claude Code 会锁定正在使用的 session。

如果尝试同时访问同一个 session，会看到错误：
```
Error: Session ID <uuid> is already in use.
```

**解决方法：**
- 使用 `--fork-session` 参数创建分支（如果需要）
- 或者在不同目录中使用不同的研究项目

---

## 技术细节

### Claude Code CLI 版本要求

**最低版本：** Claude Code 2.0+

**检查版本：**
```bash
claude --version
```

### jq 工具版本要求

**最低版本：** jq 1.5+

**安装：**
```bash
# macOS
brew install jq

# Linux (Ubuntu/Debian)
sudo apt-get install jq

# Linux (CentOS/RHEL)
sudo yum install jq
```

### Session 存储位置

**Claude Code session：**
- 路径：`~/.claude/session-env/<session-id>/`
- 格式：JSONL 文件，存储对话历史

**Claude Code 配置：**
- 路径：`~/.claude.json`
- 用途：存储项目配置和 lastSessionId

**Analyst 元数据：**
- 路径：`<项目目录>/.analyst`
- 用途：存储分析会话的 session ID 和元数据

### 参数说明

| 参数 | 用途 | 示例 |
|------|------|------|
| `-p, --print` | 打印模式，命令执行完退出 | `claude -p "question"` |
| `--output-format json` | JSON 格式输出 | `--output-format json` |
| `--resume <id>` | 恢复现有会话 | `--resume abc-123` |
| `--session-id <uuid>` | 创建新会话时指定 ID | `--session-id abc-123` |
| `--no-session-persistence` | 禁用 session 持久化 | **不使用此参数** |

---

## 与其他技能的区别

| 特性 | claude-analyst | claude-project-init |
|------|----------------|---------------------|
| **主要用途** | 研究和分析 | 代码开发 |
| **调用方式** | 直接调用本地 `claude` CLI | 通过 OpenClaw sessions_spawn |
| **Session** | Claude Code session | OpenClaw agent session |
| **持久化** | `~/.claude/session-env/` | `~/.openclaw/agents/` |
| **创建文件** | `.analyst`, `ANALYST.md` | `src/`, `package.json`, 开发结构 |
| **Git 初始化** | 否 | 是 |
| **适用场景** | 市场研究、技术调研 | 软件开发、代码编写 |

---

## 为什么直接调用本地 Claude Code？

### 优势

1. **真正的本地执行**
   - 不依赖 OpenClaw agent 系统
   - 直接使用你熟悉的 Claude Code CLI
   - 完全控制调用方式

2. **Session 管理**
   - 使用 Claude Code 原生的 session 持久化
   - `--resume` 参数正确恢复上下文
   - session 存储在标准位置

3. **简单直接**
   - 不需要配置 OpenClaw sub-agent
   - 不需要理解 OpenClaw 的 agent 机制
   - 脚本逻辑清晰易懂

4. **灵活性**
   - 可以在任何目录使用
   - 不受 OpenClaw 配置限制
   - 易于自定义和扩展

### 与 OpenClaw Agent 的区别

**OpenClaw Agent（不使用此 skill）：**
```
user → openclaw agent → Claude AI (云端) → 响应
```

**Local Claude Code（此 skill）：**
```
user → analyst run → local claude CLI → Claude AI → 响应
```

**关键区别：**
- OpenClaw agent 使用 OpenClaw 的模型配置（如 `bigmodel/glm-4.7`）
- Local Claude Code 使用你自己的 Claude Code 配置（API keys、模型选择等）
- OpenClaw agent 的 session 存储在 `~/.openclaw/agents/`
- Local Claude Code 的 session 存储在 `~/.claude/session-env/`

---

## 总结

**Claude Analyst** 是一个简单而强大的研究工具：

- ✅ 直接调用本地 Claude Code CLI
- ✅ 自动管理 session 持久化和恢复
- ✅ 保持研究上下文的连续性
- ✅ 支持跨会话的深入分析
- ✅ 每个项目独立隔离

**核心命令：**
```bash
./scripts/analyst check-env          # 检查环境
./scripts/analyst init <label>       # 初始化
./scripts/analyst run "问题"         # 运行分析
./scripts/analyst status             # 查看状态
./scripts/analyst findings           # 查看发现
```

**开始你的研究之旅吧！**
