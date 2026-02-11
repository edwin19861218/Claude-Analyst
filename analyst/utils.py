"""Utility functions for Claude Analyst."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from .config import AnalystConfig, colored, Colors
from .session import ClaudeClient


def check_environment(config: AnalystConfig, verbose: bool = True) -> bool:
    """Check if the environment is ready for Claude Analyst.

    Returns True if all checks pass, False otherwise.
    """
    all_ok = True

    if verbose:
        print(colored("=== Claude Analyst Environment Check ===", Colors.CYAN))
        print()

    # Check Claude Code CLI
    client = ClaudeClient(config)
    installed, info = client.verify_installation()
    if installed:
        if verbose:
            print(colored(f"✓ Claude Code CLI: {config.claude_cmd} ({info})", Colors.GREEN))
    else:
        if verbose:
            print(colored(f"✗ Claude Code CLI: {info}", Colors.RED))
        all_ok = False

    # Check jq
    jq_path = shutil.which("jq")
    if jq_path:
        if verbose:
            # Get jq version
            import subprocess

            try:
                result = subprocess.run([jq_path, "--version"], capture_output=True, text=True)
                version = result.stdout.strip().split()[-1] if result.returncode == 0 else ""
                print(colored(f"✓ jq tool: {jq_path} ({version})", Colors.GREEN))
            except Exception:
                print(colored(f"✓ jq tool: {jq_path}", Colors.GREEN))
    else:
        if verbose:
            print(colored("✗ jq tool: Not found", Colors.RED))
            print()
            print("Install jq:")
            print("  macOS:   brew install jq")
            print("  Linux:   sudo apt-get install jq")
        all_ok = False

    # Check current directory is writable
    project_dir = config.get_project_dir()
    if project_dir.exists() and os_access_writable(project_dir):
        if verbose:
            print(colored(f"✓ Current directory writable: {project_dir}", Colors.GREEN))
    else:
        if verbose:
            print(colored(f"✗ Current directory not writable: {project_dir}", Colors.RED))
        all_ok = False

    # Check .analyst file format if it exists
    analyst_file = config.get_analyst_file()
    if analyst_file.exists():
        from .session import AnalystSession

        session = AnalystSession.load(analyst_file)
        if session:
            if verbose:
                print(colored(f"✓ .analyst file valid (label: {session.analysis_label})", Colors.GREEN))
        else:
            if verbose:
                print(colored("✗ .analyst file format invalid", Colors.RED))
            all_ok = False

    if verbose:
        print()
        if all_ok:
            print(colored("Environment is ready! ✓", Colors.GREEN))
        else:
            print(colored("Environment check failed. Please fix the issues above.", Colors.RED))

    return all_ok


def os_access_writable(path: Path) -> bool:
    """Check if a path is writable."""
    return path.exists() and os.access(path, os.W_OK)


def find_analyst_marker(start_dir: Path | None = None) -> Path | None:
    """Find .analyst file in current directory or parent directories.

    Returns the path to the directory containing .analyst, or None if not found.
    """
    current = start_dir or Path.cwd()

    for parent in [current] + list(current.parents):
        analyst_file = parent / ".analyst"
        if analyst_file.exists():
            return parent

    return None


def print_header(title: str) -> None:
    """Print a formatted header."""
    print()
    print(colored(f"=== {title} ===", Colors.CYAN))


def print_info(label: str, value: str) -> None:
    """Print an info line with label and value."""
    print(colored(f"{label}:", Colors.CYAN), value)


def print_success(message: str) -> None:
    """Print a success message."""
    print(colored(f"✓ {message}", Colors.GREEN))


def print_warning(message: str) -> None:
    """Print a warning message."""
    print(colored(f"⚠ {message}", Colors.YELLOW))


def print_error(message: str) -> None:
    """Print an error message."""
    print(colored(f"✗ {message}", Colors.RED))


def confirm_overwrite(prompt: str, default: bool = False) -> bool:
    """Ask user for confirmation.

    Args:
        prompt: The prompt message
        default: Default value if user just presses Enter

    Returns:
        True if user confirms, False otherwise
    """
    suffix = " [Y/n]" if default else " [y/N]"

    while True:
        response = input(colored(f"{prompt}{suffix}: ", Colors.CYAN)).strip().lower()

        if not response:
            return default

        if response in ("y", "yes"):
            return True
        if response in ("n", "no"):
            return False

        print("Please answer with 'y' or 'n'.")


# Re-export commonly used items from config
__all__ = [
    "check_environment",
    "os_access_writable",
    "find_analyst_marker",
    "print_header",
    "print_info",
    "print_success",
    "print_warning",
    "print_error",
    "confirm_overwrite",
]
