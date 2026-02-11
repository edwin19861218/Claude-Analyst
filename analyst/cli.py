"""Command-line interface for Claude Analyst."""

from __future__ import annotations

import sys
from pathlib import Path

from .config import AnalystConfig, Colors, colored
from .parser import update_analyst_md
from .sandbox import ensure_sandbox_config
from .session import AnalystSession, ClaudeClient, ClaudeResponse, create_analyst_template, validate_label
from .utils import (
    check_environment,
    confirm_overwrite,
    find_analyst_marker,
    print_error,
    print_header,
    print_info,
    print_success,
    print_warning,
)


def cmd_check_env(config: AnalystConfig) -> int:
    """Check environment command."""
    if check_environment(config, verbose=True):
        return 0
    return 1


def cmd_init(config: AnalystConfig, label: str) -> int:
    """Initialize a new analysis session."""
    from .session import validate_label, validate_project_dir

    # Validate project directory name (must be English)
    is_valid, msg = validate_project_dir(config.get_project_dir())
    if not is_valid:
        print_error(msg)
        print()
        print("Please create or rename the directory with an English name:")
        print("  mkdir my-project")
        print("  cd my-project")
        print("  analyst init <label>")
        return 1

    # Validate label format
    if not validate_label(label):
        print_error("Analysis label must contain only English letters, numbers, hyphens, and underscores.")
        return 1

    analyst_file = config.get_analyst_file()
    analyst_md = config.get_analyst_md()

    # Check if already exists
    if analyst_file.exists():
        print_warning(".analyst marker file already exists in this directory.")
        print()
        if not confirm_overwrite("Do you want to create a new analysis session? This will overwrite.", default=False):
            print("Aborted.")
            return 1

    # Create .analyst file
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    session = AnalystSession(
        analysis_label=label,
        created_at=now,
        last_activity=now,
        session_id=None,
        findings_count=0,
    )
    session.save(analyst_file)
    print_success("Created .analyst marker file")

    # Create ANALYST.md template
    if not analyst_md.exists():
        with open(analyst_md, "w") as f:
            f.write(create_analyst_template(label))
        print_success("Created ANALYST.md template")
    else:
        print_warning("ANALYST.md already exists, not overwriting")

    print()
    print_success("Analysis session initialized successfully!")
    print()
    print(colored("Next steps:", Colors.CYAN))
    print("  1. Edit ANALYST.md to add your goals and context")
    print("  2. Use `analyst run \"your question\"` to send questions to Claude Code")
    print("  3. Session ID will be automatically saved to .analyst after first interaction")
    print()
    print(colored("Session metadata:", Colors.CYAN))
    print(f"  Label:    {label}")
    print(f"  Created:  {now.isoformat()}")
    print(f"  Location: {config.get_project_dir()}")
    print()
    print(colored("Quick start:", Colors.CYAN))
    print(f'  analyst run "What is the main focus of this research?"')
    print()

    return 0


def cmd_run(config: AnalystConfig, question: str) -> int:
    """Run an analysis question."""
    # Check .analyst exists
    analyst_file = config.get_analyst_file()
    if not analyst_file.exists():
        print_error(".analyst marker file not found in current directory.")
        print()
        print("Please run `analyst init <label>` to initialize an analysis session first.")
        return 1

    # Load session
    session = AnalystSession.load(analyst_file)
    if not session:
        print_error("Failed to load .analyst file.")
        return 1

    # Ensure sandbox config
    try:
        ensure_sandbox_config(config)
    except RuntimeError as e:
        print_error(str(e))
        return 1

    print()
    print_header("Running Analysis")
    print_info("Label", session.analysis_label)
    print_info("Project", str(config.get_project_dir()))
    print_info("Question", question)
    print()

    # Run Claude Code
    print(colored("--- Claude Code Response ---", Colors.CYAN))
    print()

    client = ClaudeClient(config)
    response: ClaudeResponse = client.run(question, session.session_id)

    # Display response
    if response.text:
        print(response.text)
    elif response.raw_output:
        # Try to display raw output
        print(response.raw_output)
    else:
        print_warning("No output received from Claude Code")

    print()

    # Update ANALYST.md with structured findings
    analyst_md = config.get_analyst_md()
    if analyst_md.exists():
        try:
            success, msg = update_analyst_md(analyst_md, question, response.text or response.raw_output or "")
            if success:
                print_success(msg)
            else:
                print_warning(f"Failed to update ANALYST.md: {msg}")
        except Exception as e:
            print_warning(f"Failed to update ANALYST.md: {e}")
    else:
        print_warning("ANALYST.md not found, skipping findings update")

    print()

    # Get session ID
    session_id_out = response.session_id
    if not session_id_out:
        session_id_out = client.get_session_id_from_config()

    # Update session
    print_header("Session Info")

    if session_id_out:
        print_info("Session ID", session_id_out)
        session.update_session_id(session_id_out)
        session.update_activity()
        session.increment_findings()
        session.save(analyst_file)
        print_success("Updated .analyst file with session_id")
    else:
        print_warning("Could not determine session ID")

    print_info("Project", str(config.get_project_dir()))
    print()

    # Show next steps
    print_header("Next Steps")
    print()
    print("To continue this analysis:")
    print('  analyst run "your next question"')
    print()
    print("To check session status:")
    print("  analyst status")
    print()
    print("To document findings:")
    print("  vim ANALYST.md  # or your preferred editor")
    print()

    return 0


def cmd_status(config: AnalystConfig) -> int:
    """Show session status."""
    analyst_file = config.get_analyst_file()

    if not analyst_file.exists():
        print_error("No .analyst file found in current directory.")
        print()
        print("Run `analyst init <label>` to create a new analysis session.")
        return 1

    session = AnalystSession.load(analyst_file)
    if not session:
        print_error("Failed to load .analyst file.")
        return 1

    print_header("Analysis Session Status")
    print()
    print_info("Label", session.analysis_label)
    print_info("Created", session.created_at.isoformat())
    print_info("Last Activity", session.last_activity.isoformat())
    print_info("Session ID", session.session_id or "(not yet created)")
    print_info("Findings Count", str(session.findings_count))
    print_info("Project", str(config.get_project_dir()))
    print()

    analyst_md = config.get_analyst_md()
    if analyst_md.exists():
        print_success("ANALYST.md exists")
    else:
        print_warning("ANALYST.md not found")

    settings_file = config.get_settings_file()
    if settings_file.exists():
        print_success("Sandbox config exists (.claude/settings.local.json)")
    else:
        print_warning("Sandbox config not found")

    print()

    return 0


def cmd_findings(config: AnalystConfig) -> int:
    """Show research findings."""
    analyst_md = config.get_analyst_md()

    if not analyst_md.exists():
        print_error("ANALYST.md file not found.")
        print()
        print("Run `analyst init <label>` to create a new analysis session.")
        return 1

    # Check if file is empty
    if analyst_md.stat().st_size == 0:
        print_warning("ANALYST.md is empty.")
        return 0

    print_header("Research Findings")
    print()

    # Print file contents
    with open(analyst_md) as f:
        print(f.read())

    return 0


def main(argv: list[str] | None = None) -> int:
    """Main CLI entry point."""
    if argv is None:
        argv = sys.argv[1:]

    if not argv:
        print_usage()
        return 1

    command = argv[0]

    # Load config
    config = AnalystConfig.from_env()

    # Handle commands
    if command == "check-env":
        return cmd_check_env(config)
    elif command == "init":
        if len(argv) < 2:
            print_error("Usage: analyst init <label>")
            return 1
        return cmd_init(config, argv[1])
    elif command == "run":
        if len(argv) < 2:
            print_error("Usage: analyst run \"your question\"")
            return 1
        question = " ".join(argv[1:])
        return cmd_run(config, question)
    elif command == "status":
        return cmd_status(config)
    elif command == "findings":
        return cmd_findings(config)
    elif command in ("-h", "--help", "help"):
        print_usage()
        return 0
    else:
        print_error(f"Unknown command: {command}")
        print()
        print_usage()
        return 1


def print_usage() -> None:
    """Print usage information."""
    print("Claude Analyst - Research and analysis tool for Claude Code")
    print()
    print("Usage: analyst <command> [arguments]")
    print()
    print("Commands:")
    print("  check-env              Check environment (Claude Code, jq, permissions)")
    print("  init <label>           Initialize a new analysis session")
    print("  run \"<question>\"       Run an analysis question")
    print("  status                 Show session status")
    print("  findings               Show research findings from ANALYST.md")
    print("  help, -h, --help       Show this help message")
    print()
    print("Examples:")
    print("  analyst check-env")
    print("  analyst init ai-painting-tools")
    print('  analyst run "Analyze the AI painting ecosystem"')
    print("  analyst status")
    print("  analyst findings")


if __name__ == "__main__":
    sys.exit(main())
