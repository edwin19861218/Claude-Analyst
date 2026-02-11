"""Claude Analyst - Research and analysis tool for Claude Code.

This module provides a Python interface for managing research analysis sessions
with Claude Code CLI, supporting session persistence and context continuity.
"""

__version__ = "4.3.0"

from .cli import main
from .config import AnalystConfig, SandboxConfig, colored
from .parser import AnalystMdTemplate, ParsedResponse, parse_claude_response, update_analyst_md
from .sandbox import check_sandbox_requirements, create_sandbox_config
from .session import AnalystSession, ClaudeClient, ClaudeResponse, create_analyst_template, validate_label, validate_project_dir
from .utils import check_environment, find_analyst_marker

__all__ = [
    # Version
    "__version__",
    # CLI
    "main",
    # Config
    "AnalystConfig",
    "SandboxConfig",
    "colored",
    # Parser
    "AnalystMdTemplate",
    "ParsedResponse",
    "parse_claude_response",
    "update_analyst_md",
    # Sandbox
    "check_sandbox_requirements",
    "create_sandbox_config",
    # Session
    "AnalystSession",
    "ClaudeClient",
    "ClaudeResponse",
    "create_analyst_template",
    "validate_label",
    "validate_project_dir",
    # Utils
    "check_environment",
    "find_analyst_marker",
]
