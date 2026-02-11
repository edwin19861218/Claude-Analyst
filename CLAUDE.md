# Claude Analyst

## 项目概述

**Claude Analyst** 是一个研究分析工具，通过调用本地 Claude Code CLI 来管理持久化的分析会话。它支持上下文连续性和会话恢复，适用于市场研究、技术调研、产品对比等需要连续对话场景的分析任务。

## 核心功能

- **会话持久化**：自动管理和恢复 Claude Code session
- **上下文连续性**：通过 `--resume` 参数保持对话上下文
- **OS 级别沙盒**：使用 Claude Code 原生沙盒隔离（macOS Seatbelt / Linux bubblewrap）
- **模板格式填充**：按既定模板格式填充 ANALYST.md，不盲目追加
- **智能文件管理**：基于主题自动命名文件，同一主题自动合并更新
- **项目目录验证**：确保项目目录名为英文

## 项目结构

```
claude-analyst/
├── analyst/                    # Python 模块
│   ├── __init__.py
│   ├── cli.py                  # CLI 命令处理
│   ├── config.py               # 配置管理
│   ├── session.py              # Session 管理、PTY 执行
│   ├── sandbox.py              # 沙盒配置
│   ├── parser.py               # 响应解析器、智能输出处理
│   └── utils.py                # 工具函数
├── scripts/
│   └── analyst                 # 可执行 CLI 入口
├── SKILL.md                    # Skill 技术文档
├── README.md                   # 快速开始指南
├── CLAUDE.md                   # 本文档
└── CHANGELOG.md                # 更新日志
```

## 使用方式

### 命令

```bash
analyst check-env              # 检查环境
analyst init <label>           # 初始化分析会话
analyst run "<question>"       # 运行分析
analyst status                 # 查看会话状态
analyst findings               # 查看研究发现
```

### 工作流程

```bash
# 1. 创建英文命名的项目目录
mkdir my-research
cd my-research

# 2. 初始化分析会话
/path/to/skill/analyst init research-label

# 3. 运行分析（自动记录到 ANALYST.md）
/path/to/skill/analyst run "研究问题"

# 4. 后续分析（自动复用 session）
/path/to/skill/analyst run "深入分析"
```

## 生成的文件

在项目目录中创建：

| 文件/目录 | 用途 |
|----------|------|
| `.analyst` | 会话元数据（session_id、创建时间等） |
| `ANALYST.md` | 研究报告，按模板结构填充 |
| `<topic>.md` | 主题研究文件（如 `user-groups-scenarios.md`） |
| `.claude/settings.local.json` | Claude Code 沙盒配置 |

### ANALYST.md 模板结构

```markdown
# Analysis: {label}

## Goals
[用户手动填充研究目标]

## Context
[用户手动填充背景信息]

## Findings
[自动填充，每次运行追加新发现]

### 2026-02-11 - 研究问题标题
- **Investigation**: 探索的问题
- **Conclusion**: 研究结论
- **Evidence**: 关键证据
- **Details**: 链接到详细文件（如有）

## Questions Asked
[自动填充，记录所有问题和简要回答]

1. 2026-02-11 10:30 - 问题
   Answer: 简要回答 (see [detail.md](detail.md))

## Recommendations
[用户手动填充或由分析师补充]

## Next Steps
[用户手动填充或由分析师补充]
```

### 智能文件管理

**主题文件命名**：
- 从问题中自动提取主题关键词
- 生成有意义的文件名，如 `user-groups-scenarios.md`
- 同一主题的后续研究自动合并到已有文件

**填充策略**：
- 首次运行：替换占位符内容
- 后续运行：追加到对应章节，保持结构

## 技术特性

### PTY 执行

使用 Python `pty` 模块执行 Claude Code CLI，确保：
- 避免非 TTY 环境导致的挂起
- 正确处理输出和 JSON 解析
- 支持 5 分钟超时自动终止

### 沙盒配置

自动创建 `.claude/settings.local.json`：
```json
{
  "sandbox": {
    "enabled": true,
    "autoAllowBashIfSandboxed": true
  }
}
```

**安全隔离：**
- 文件系统：只能读写当前目录（OS 级别强制）
- 网络：默认阻止所有访问
- 子进程：继承相同安全边界

### Session 管理

- 首次调用：创建新 session
- 后续调用：使用 `--resume <session-id>` 复用
- Session ID 自动保存到 `.analyst` 文件

## 环境要求

- **Python 3.10+**
- **Claude Code CLI** - https://code.anthropic.com/docs
- **jq 工具** - `brew install jq`

## 开发说明

### 模块导入

```python
# 核心
from analyst import AnalystConfig, ClaudeClient, AnalystSession

# 验证
from analyst import validate_label, validate_project_dir

# 响应解析和模板管理
from analyst import AnalystMdTemplate, parse_claude_response, update_analyst_md, ParsedResponse
```

### 扩展命令

在 `cli.py` 中添加新命令：
1. 创建 `cmd_xxx(config, ...)` 函数
2. 在 `main()` 中添加命令分支
3. 更新 `print_usage()` 显示帮助

### 添加新功能

- Session 相关：修改 `session.py`
- 配置相关：修改 `config.py`
- 沙盒相关：修改 `sandbox.py`
- 响应解析：修改 `parser.py`
- 工具函数：修改 `utils.py`

## 注意事项

1. **项目目录名必须是英文**：只允许 a-z, A-Z, 0-9, -, _
2. **首次运行会创建沙盒配置**：需要 PTY 支持（macOS 开箱即用）
3. **Session 可能被锁定**：同一 session 不能在多终端同时使用
4. **网络默认被阻止**：如需访问，需手动配置 `allowedDomains`
