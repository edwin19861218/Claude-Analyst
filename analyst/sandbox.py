"""Sandbox configuration management for Claude Analyst."""

from __future__ import annotations

import sys
from pathlib import Path

from .config import AnalystConfig, SandboxConfig, colored, Colors


def create_sandbox_config(config: AnalystConfig) -> bool:
    """Create Claude Code sandbox configuration in the project directory.

    Returns True if config was created or already exists, False on error.
    """
    settings_file = config.get_settings_file()

    # Check if already exists
    if settings_file.exists():
        return True

    # Create .claude directory and settings file
    try:
        SandboxConfig.default().write_to(settings_file)
        _print_sandbox_info()
        return True
    except (IOError, OSError) as e:
        print(colored(f"Error creating sandbox config: {e}", Colors.RED))
        return False


def _print_sandbox_info() -> None:
    """Print information about the sandbox configuration."""
    config = SandboxConfig.default()
    print(colored("✓ Created .claude/settings.local.json with sandbox enabled", Colors.GREEN))
    print()
    print(colored("Sandbox configuration:", Colors.CYAN))
    print("  - Enabled: true")
    print("  - Auto-approve: true")
    print("  - Filesystem: Read/write current directory and subdirectories only (default)")
    print(f"  - Network: Restricted to allowed domains ({config.allowed_domains})")
    print()

    # Detect OS and show isolation mechanism
    if sys.platform == "darwin":
        isolation = "Seatbelt framework"
    elif sys.platform.startswith("linux"):
        isolation = "bubblewrap"
    else:
        isolation = "OS-specific sandbox"

    print(colored(f"Note: This uses OS-level sandboxing:", Colors.CYAN))
    print(f"  - {sys.platform.capitalize()}: {isolation}")
    print()
    print(colored("The sandbox enforces filesystem isolation at the OS level.", Colors.CYAN))
    print(colored("No --allow-dangerously-skip-permissions needed!", Colors.CYAN))


def check_sandbox_requirements() -> tuple[bool, str]:
    """Check if system meets sandbox requirements.

    Returns (is_compatible, message).
    """
    if sys.platform == "darwin":
        # macOS has Seatbelt built-in
        return True, "macOS: Seatbelt sandboxing available (built-in)"

    if sys.platform.startswith("linux"):
        # Linux requires bubblewrap
        import shutil

        if shutil.which("bubblewrap"):
            return True, "Linux: bubblewrap sandboxing available"
        return (
            False,
            "Linux: bubblewrap required - install with: sudo apt-get install bubblewrap socat",
        )

    # Other platforms
    return (
        False,
        f"Sandboxing not fully supported on {sys.platform}. Use SANDBOX_MODE=false to disable.",
    )


def ensure_sandbox_config(config: AnalystConfig) -> None:
    """Ensure sandbox configuration exists, creating if necessary.

    Raises RuntimeError if sandbox is enabled but requirements are not met.
    """
    if not config.sandbox_mode:
        print(colored("Sandbox: Disabled", Colors.YELLOW))
        return

    # Check requirements
    is_compatible, message = check_sandbox_requirements()
    if not is_compatible:
        raise RuntimeError(f"Sandbox requirements not met: {message}")

    # Create config if needed
    if create_sandbox_config(config):
        print(colored("Sandbox: Enabled (OS-level isolation)", Colors.CYAN))
