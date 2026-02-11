# Claude Analyst - 快速开始指南

## 概述

**Claude Analyst** 是一个直接调用**本地 Claude Code CLI** 的研究分析工具，支持会话持久化和上下文连续性。

## 核心特性

- ✅ 直接调用本地 `claude` CLI
- ✅ 自动管理 session 持久化（`--resume` 参数）
- ✅ 支持跨会话的上下文连续性
- ✅ 独立的研究项目目录
- ✅ 完整的文件结构（`.analyst` + `ANALYST.md`）
- ✅ **Python 实现** - 可作为模块导入或 CLI 使用

## 安装位置

这是 **OpenClaw skill**，安装到 OpenClaw 的 skills 目录：

```
/opt/homebrew/lib/node_modules/openclaw/skills/claude-analyst/
```

或通过符号链接到自定义路径。

## 前置条件

1. **Python 3.10+** - 用于运行 analyst CLI
2. **Claude Code CLI** - 安装自 https://code.anthropic.com/docs
3. **jq 工具** - 用于 JSON 解析
   ```bash
   brew install jq  # macOS
   ```

## 快速开始

### 1. 环境检查

```bash
cd /path/to/your-project
<skill-path>/claude-analyst/scripts/analyst check-env
```

### 2. 初始化分析会话

```bash
<skill-path>/claude-analyst/scripts/analyst init <分析标签>

# 示例
./scripts/analyst init ai-painting-tools
```

这会创建：
- `.analyst` - 会话元数据
- `ANALYST.md` - 研究发现文件

### 3. 运行分析

```bash
<skill-path>/claude-analyst/scripts/analyst run "你的研究问题"

# 示例
./scripts/analyst run "研究 AI 绘图工具的生态系统"
```

**首次调用：** 创建新 session
**后续调用：** 自动恢复 session（使用 `--resume`）

**默认启用的功能：**
- ✅ **真沙盒**：OS 级别隔离（macOS Seatbelt / Linux bubblewrap）
- ✅ 文件系统限制：只能读写当前目录及其子目录
- ✅ 网络隔离：默认阻止所有网络访问
- ✅ 自动批准：沙盒内的命令无需手动确认

### 沙盒工作原理

**首次运行时自动配置：**

```bash
# 自动创建 .claude/settings.local.json
{
  "sandbox": {
    "enabled": true,              # 启用沙盒
    "autoAllowBashIfSandboxed": true  # 自动批准沙盒内的命令
  }
}
```

**安全隔离：**

| 层面 | 实现 |
|--------|--------|
| 文件系统 | 默认只能读写当前目录（自动限制） |
| 网络访问 | 代理服务器控制域名访问（默认阻止所有） |
| OS 级别 | macOS: Seatbelt / Linux: bubblewrap |
| 子进程 | 继承相同的安全边界 |

### 配置选项

| 环境变量 | 默认值 | 说明 |
|----------|---------|------|
| `SANDBOX_MODE` | `true` | 启用 OS 级别沙盒 |
| `CLAUDE_CMD` | `claude` | Claude Code CLI 命令（使用系统 PATH）|

**示例：**
```bash
# 禁用沙盒（不推荐，失去 OS 级别保护）
SANDBOX_MODE=false ./scripts/analyst run "你的问题"

# 使用不同的 Claude Code 路径
CLAUDE_CMD=/usr/local/bin/claude ./scripts/analyst run "你的问题"
```

### 高级沙盒配置（可选）

手动编辑 `.claude/settings.local.json` 自定义沙盒行为：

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

**配置说明：**
- `excludedCommands`: 在沙盒外运行的命令
- `network.allowedDomains`: 允许访问的网络域名
- `network.allowLocalBinding`: 允许绑定本地端口

### 前提条件

**Linux/WSL2 需要安装依赖：**
```bash
sudo apt-get install bubblewrap socat  # Ubuntu/Debian
sudo dnf install bubblewrap socat  # Fedora
```

**macOS 开箱即用（无需额外依赖）。**

### 4. 查看状态

```bash
<skill-path>/claude-analyst/scripts/analyst status
```

### 5. 查看研究发现

```bash
<skill-path>/claude-analyst/scripts/analyst findings
```

## 命令参考

| 命令 | 功能 |
|------|------|
| `analyst check-env` | 检查环境（Claude Code、jq、权限等） |
| `analyst init <label>` | 初始化分析会话 |
| `analyst run "<question>"` | 运行分析（自动管理 session） |
| `analyst status` | 查看会话状态 |
| `analyst findings` | 查看研究发现 |

## 完整工作流示例

```bash
# 1. 进入项目目录
cd /path/to/your/project

# 2. 初始化分析会话
./scripts/analyst init cloud-infrastructure

# 3. 第一个研究问题
./scripts/analyst run "研究云基础设施市场的主要玩家"

# 4. 深入研究（session 自动恢复）
./scripts/analyst run "对比 AWS、Azure、GCP 的定价策略"

# 5. 查看状态
./scripts/analyst status

# 6. 查看发现
./scripts/analyst findings
```

## 技术细节

### Session 管理

**创建新 session：**
```bash
claude -p "question" --output-format json
```

**恢复现有 session：**
```bash
claude -p "question" --resume <session-id> --output-format json
```

**提取 session ID：**
1. 优先从 JSON 输出提取（`sessionId` 或 `meta.sessionId`）
2. 如果没有，从 `~/.claude.json` 读取（`projects["<路径>"].lastSessionId`）

### 文件结构

```
/path/to/your-project/
├── .analyst              # 会话元数据
│   ├── analysis_label
│   ├── created_at
│   ├── last_activity
│   ├── session_id
│   └── findings_count
├── ANALYST.md            # 研究发现和上下文
│   ├── Goals
│   ├── Context
│   ├── Findings
│   ├── Questions Asked
│   ├── Recommendations
│   └── Next Steps
└── .claude/
    └── settings.local.json  # 沙盒配置
```

### Session 存储

- **Claude Code session**: `~/.claude/session-env/<session-id>/`
- **Claude Code 配置**: `~/.claude.json`
- **Analyst 元数据**: `<项目目录>/.analyst`

## 常见问题

### Q: Session ID 为空怎么办？

**A:** 首次调用时可能为空，这是正常的。下次调用时会自动填充。

### Q: 如何确认 session 恢复成功？

**A:** 后续的问题应该能记住之前的上下文（例如"其中"指代之前的内容）。

### Q: 可以同时使用多个研究项目吗？

**A:** 可以！每个目录都是独立的，有自己的 `.analyst` 和 session。

## 参考文档

完整的文档请查看：`SKILL.md`

## 故障排除

### 错误：Session ID already in use

**原因：** 另一个终端正在使用这个 session

**解决：**
- 关闭其他使用该 session 的终端
- 或使用不同的项目目录

### 错误：jq not found

**解决：**
```bash
brew install jq
```

### 错误：Claude Code CLI not found

**解决：**
- 安装 Claude Code CLI: https://code.anthropic.com/docs
- 或设置 `CLAUDE_CMD` 环境变量指向你的安装路径

---

**开始你的研究之旅吧！** 🚀
