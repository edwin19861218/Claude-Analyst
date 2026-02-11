"""Configuration management for Claude Analyst."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass
class AnalystConfig:
    """Configuration for Claude Analyst."""

    claude_cmd: str = "claude"
    sandbox_mode: bool = True
    project_dir: Path | None = None

    @classmethod
    def from_env(cls) -> AnalystConfig:
        """Load configuration from environment variables."""
        return cls(
            claude_cmd=os.getenv("CLAUDE_CMD", "claude"),
            sandbox_mode=os.getenv("SANDBOX_MODE", "true").lower() == "true",
            project_dir=Path.cwd(),
        )

    def get_project_dir(self) -> Path:
        """Get the project directory."""
        return self.project_dir or Path.cwd()

    def get_analyst_file(self) -> Path:
        """Get the path to the .analyst marker file."""
        return self.get_project_dir() / ".analyst"

    def get_analyst_md(self) -> Path:
        """Get the path to the ANALYST.md file."""
        return self.get_project_dir() / "ANALYST.md"

    def get_claude_dir(self) -> Path:
        """Get the path to the .claude directory."""
        return self.get_project_dir() / ".claude"

    def get_settings_file(self) -> Path:
        """Get the path to the Claude settings file."""
        return self.get_claude_dir() / "settings.local.json"

    def get_claude_json(self) -> Path:
        """Get the path to the Claude Code config file."""
        return Path.home() / ".claude.json"


@dataclass
class SandboxConfig:
    """Sandbox configuration for Claude Code."""

    enabled: bool = True
    auto_allow_bash_if_sandboxed: bool = True
    excluded_commands: list[str] | None = None
    allowed_domains: list[str] | None = None
    allow_local_binding: bool = False

    def to_dict(self) -> dict:
        """Convert to dictionary format for settings.local.json."""
        config = {
            "$schema": "https://json.schemastore.org/claude-code-settings.json",
            "sandbox": {
                "enabled": self.enabled,
                "autoAllowBashIfSandboxed": self.auto_allow_bash_if_sandboxed,
            },
        }

        # Add optional fields
        if self.excluded_commands:
            config["sandbox"]["excludedCommands"] = self.excluded_commands

        if self.allowed_domains or self.allow_local_binding:
            config["sandbox"]["network"] = {}
            if self.allowed_domains:
                config["sandbox"]["network"]["allowedDomains"] = self.allowed_domains
            if self.allow_local_binding:
                config["sandbox"]["network"]["allowLocalBinding"] = True

        return config

    @classmethod
    def default(cls) -> SandboxConfig:
        """Get default sandbox configuration."""
        return cls(
            allowed_domains=[
                "api.anthropic.com"
            ]
        )

    def write_to(self, path: Path) -> None:
        """Write sandbox configuration to a file."""
        import json

        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)


# Color codes for terminal output
class Colors:
    """ANSI color codes for terminal output."""

    RED = "\033[0;31m"
    GREEN = "\033[0;32m"
    YELLOW = "\033[1;33m"
    BLUE = "\033[0;34m"
    CYAN = "\033[0;36m"
    NC = "\033[0m"  # No Color


def colored(text: str, color: str) -> str:
    """Return colored text for terminal output."""
    return f"{color}{text}{Colors.NC}"
