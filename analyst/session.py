"""Session management for Claude Analyst."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import AnalystConfig, colored, Colors


@dataclass
class AnalystSession:
    """Session metadata for an analysis project."""

    analysis_label: str
    created_at: datetime
    last_activity: datetime
    session_id: str | None = None
    findings_count: int = 0

    def __post_init__(self):
        """Validate session data after initialization."""
        if isinstance(self.created_at, str):
            self.created_at = datetime.fromisoformat(self.created_at)
        if isinstance(self.last_activity, str):
            self.last_activity = datetime.fromisoformat(self.last_activity)

    @classmethod
    def load(cls, path: Path) -> AnalystSession | None:
        """Load session from .analyst file."""
        if not path.exists():
            return None

        data = {}
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    data[key.strip()] = value.strip()

        return cls(
            analysis_label=data.get("analysis_label", ""),
            created_at=datetime.fromisoformat(data.get("created_at", datetime.now(timezone.utc).isoformat())),
            last_activity=datetime.fromisoformat(data.get("last_activity", datetime.now(timezone.utc).isoformat())),
            session_id=data.get("session_id") or None,
            findings_count=int(data.get("findings_count", 0)),
        )

    def save(self, path: Path) -> None:
        """Save session to .analyst file."""
        with open(path, "w") as f:
            f.write("# Claude Analyst Session Metadata\n")
            f.write(f"analysis_label={self.analysis_label}\n")
            f.write(f"created_at={self.created_at.isoformat()}\n")
            f.write(f"last_activity={self.last_activity.isoformat()}\n")
            f.write(f"session_id={self.session_id or ''}\n")
            f.write(f"findings_count={self.findings_count}\n")

    def update_activity(self) -> None:
        """Update the last activity timestamp to now."""
        self.last_activity = datetime.now(timezone.utc)

    def update_session_id(self, session_id: str) -> None:
        """Update the session ID."""
        self.session_id = session_id

    def increment_findings(self) -> None:
        """Increment the findings count."""
        self.findings_count += 1


@dataclass
class ClaudeResponse:
    """Response from Claude Code CLI."""

    text: str | None
    session_id: str | None
    raw_output: str
    exit_code: int


class ClaudeClient:
    """Client for interacting with Claude Code CLI."""

    def __init__(self, config: AnalystConfig):
        """Initialize the Claude Code client."""
        self.config = config
        self.claude_cmd = config.claude_cmd

    def run(self, question: str, session_id: str | None = None) -> ClaudeResponse:
        """Run a question through Claude Code CLI using PTY for proper TTY emulation."""
        import os
        import pty
        import select
        import time

        # Build command arguments
        args = [
            self.claude_cmd,
            "--print",
            question,
            "--output-format",
            "json",
            "--permission-mode",
            "acceptEdits"
        ]

        if session_id:
            args.extend(["--resume", session_id])

        # Create pseudo-terminal for proper TTY emulation
        # Some CLI tools detect non-TTY environment and hang or change behavior
        master_fd, slave_fd = pty.openpty()

        # Fork process
        pid = os.fork()

        if pid == 0:  # Child process
            # Create new session
            os.setsid()
            # Set slave_fd as stdin, stdout, stderr
            os.dup2(slave_fd, 0)
            os.dup2(slave_fd, 1)
            os.dup2(slave_fd, 2)
            # Close fds
            os.close(slave_fd)
            os.close(master_fd)
            # Execute command
            env = os.environ.copy()
            try:
                os.execvpe(self.claude_cmd, args, env)
            except OSError:
                # Exit with error if exec fails
                os._exit(1)
        else:  # Parent process
            os.close(slave_fd)

            output_chunks = []
            start_time = time.time()
            timeout = 300  # 5 minutes

            try:
                while True:
                    # Check timeout
                    if time.time() - start_time > timeout:
                        # Timeout - kill child process
                        try:
                            os.killpg(os.getpgid(pid), 9)  # SIGKILL
                        except (OSError, ProcessLookupError):
                            pass
                        break

                    # Use select to check if data is available
                    try:
                        rlist, _, _ = select.select([master_fd], [], [], 0.1)
                    except (select.error, OSError):
                        break

                    if master_fd in rlist:
                        try:
                            data = os.read(master_fd, 4096)
                            if not data:
                                break
                            output_chunks.append(data)
                        except OSError:
                            break

                    # Check if child process has exited
                    pid_result, status = os.waitpid(pid, os.WNOHANG)
                    if pid_result != 0:
                        # Process has exited, read any remaining data
                        try:
                            while True:
                                data = os.read(master_fd, 4096)
                                if not data:
                                    break
                                output_chunks.append(data)
                        except OSError:
                            pass
                        break

                    # Small sleep to avoid busy waiting
                    time.sleep(0.01)

            except Exception:
                pass
            finally:
                os.close(master_fd)
                # Wait for child process and get exit status
                try:
                    pid_result, status = os.waitpid(pid, 0)
                    exit_code = os.WEXITSTATUS(status) if os.WIFEXITED(status) else 1
                except (OSError, ChildProcessError):
                    exit_code = 1

        # Decode output
        raw_output = b''.join(output_chunks).decode('utf-8', errors='replace')

        # Clean ANSI escape sequences and other terminal control characters
        # These are added by PTY and can interfere with JSON parsing
        import re
        # Remove ANSI escape sequences
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        clean_output = ansi_escape.sub('', raw_output)
        # Remove other common control sequences
        clean_output = re.sub(r'\[\?1004[hl]', '', clean_output)  # bracketed paste mode
        clean_output = re.sub(r'\[\?2004[hl]', '', clean_output)  # auto margin mode
        clean_output = re.sub(r'\[\?25[hl]', '', clean_output)    # cursor visibility
        clean_output = re.sub(r'\]8;.*?', '', clean_output)      # OSC sequences
        clean_output = re.sub(r'\[\d+[A-Z]', '', clean_output)    # cursor movement

        # Extract JSON from output by finding the first { and matching braces
        json_start = clean_output.find('{')
        if json_start >= 0:
            brace_count = 0
            in_string = False
            escape_next = False
            json_end = json_start

            for i in range(json_start, len(clean_output)):
                char = clean_output[i]

                if escape_next:
                    escape_next = False
                    continue

                if char == '\\':
                    escape_next = True
                    continue

                if char == '"':
                    in_string = not in_string
                    continue

                if not in_string:
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            json_end = i + 1
                            break

            clean_output = clean_output[json_start:json_end]

        # Parse JSON output
        session_id_out: str | None = None
        text_out: str | None = None

        if clean_output:
            try:
                data = json.loads(clean_output)
                # Try multiple possible field names for text content
                text_out = (
                    data.get("result") or           # Claude Code CLI format
                    data.get("text") or             # Alternative format
                    data.get("content")             # Alternative format
                )
                # Try multiple possible field names for session ID
                session_id_out = (
                    data.get("session_id") or       # Claude Code CLI format (snake_case)
                    data.get("sessionId") or        # Alternative format (camelCase)
                    data.get("meta", {}).get("sessionId") or
                    data.get("meta", {}).get("session_id")
                )
            except json.JSONDecodeError:
                pass

        return ClaudeResponse(
            text=text_out,
            session_id=session_id_out,
            raw_output=raw_output,
            exit_code=exit_code,
        )

    def get_session_id_from_config(self) -> str | None:
        """Get session ID from ~/.claude.json."""
        claude_json = self.config.get_claude_json()
        if not claude_json.exists():
            return None

        try:
            with open(claude_json) as f:
                data = json.load(f)

            project_path = str(self.config.get_project_dir())
            return data.get("projects", {}).get(project_path, {}).get("lastSessionId")
        except (json.JSONDecodeError, IOError):
            return None

    def verify_installation(self) -> tuple[bool, str]:
        """Verify Claude Code CLI is installed and working."""
        import subprocess

        try:
            result = subprocess.run(
                [self.claude_cmd, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                return True, result.stdout.strip()
            return False, "Claude Code CLI returned non-zero exit code"
        except FileNotFoundError:
            return False, f"Claude Code CLI not found at: {self.claude_cmd}"
        except subprocess.TimeoutExpired:
            return False, "Claude Code CLI timed out"
        except Exception as e:
            return False, str(e)


def validate_label(label: str) -> bool:
    """Validate analysis label format (English letters, numbers, hyphens, underscores only)."""
    return bool(re.match(r"^[a-zA-Z0-9_-]+$", label))


def validate_project_dir(project_dir: Path) -> tuple[bool, str]:
    """Validate that project directory name is English-only.

    Args:
        project_dir: The project directory path to validate

    Returns:
        tuple: (is_valid, message)
        - is_valid: True if directory name is English-only
        - message: Error message if invalid, success message if valid
    """
    dir_name = project_dir.name

    # Check if directory name contains only ASCII characters (English letters, numbers, hyphens, underscores)
    if not re.match(r"^[a-zA-Z0-9_-]+$", dir_name):
        return False, f"Project directory name '{dir_name}' must contain only English letters, numbers, hyphens, and underscores. Please create/rename the directory with an English name."

    return True, f"Project directory validated: '{dir_name}'"


def create_analyst_template(label: str) -> str:
    """Create the content for ANALYST.md template."""
    return f"""# Analysis: {label}

## Goals
[Describe what you want to achieve with this analysis]

## Context
[Provide relevant background information about the project, constraints, assumptions, etc.]

## Findings
[Document findings here as they emerge]

### <Date> - Finding Title
- **Issue/Hypothesis**: Description of the problem or hypothesis being investigated
- **Investigation**: What was explored and how
- **Conclusion**: Result or decision reached
- **Evidence**: File references, code snippets, metrics, logs
- **Impact**: Significance and implications

## Questions Asked
[Track questions asked to Claude Code for session continuity]

1. [Date] - <Question>
   Answer: [Brief summary]

## Recommendations
[Actionable recommendations based on findings]

## Next Steps
[Follow-up items and future investigation areas]

---

*This file is automatically updated as the analysis progresses.*
"""
