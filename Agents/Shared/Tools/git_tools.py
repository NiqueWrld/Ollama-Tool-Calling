"""Git tools shared by the agents. Each project folder is its own git repository.

Read-only tools (status, diff, log) are safe for every agent. git_commit is
only given to agents that change code. Nothing here pushes, resets, or
deletes history.
"""

import subprocess

from .project_tools import MAX_OUTPUT, _definition, project_root

# Commits are made as the agent team, never with the user's own identity.
GIT_IDENTITY = ("-c", "user.name=Project Team AI", "-c", "user.email=agents@localhost")

GITIGNORE = """.venv/
venv/
__pycache__/
*.py[cod]
.pytest_cache/
node_modules/
dist/
build/
.env
.preview.log
"""


def _git(root, *args, timeout=60):
    try:
        result = subprocess.run(
            ["git", *GIT_IDENTITY, *args],
            cwd=project_root(root), capture_output=True, text=True, timeout=timeout,
        )
    except FileNotFoundError:
        return 127, "git is not installed."
    except subprocess.TimeoutExpired:
        return 124, "git timed out."
    return result.returncode, (result.stdout + result.stderr).strip()


def ensure_repo(root):
    """Make the project a git repository with a sensible .gitignore."""
    base = project_root(root)
    if (base / ".git").exists():
        return "Repository already exists."
    ignore = base / ".gitignore"
    if not ignore.exists():
        ignore.write_text(GITIGNORE, encoding="utf-8")
    code, output = _git(root, "init", "-b", "main")
    if code != 0:
        return f"Error: git init failed: {output}"
    return "Initialised git repository."


def git_status(root):
    ensure_repo(root)
    code, output = _git(root, "status", "--short", "--branch")
    return output or "Nothing to report."


def git_diff(root, path=""):
    ensure_repo(root)
    args = ["diff", "HEAD", "--stat", "--patch"]
    code, output = _git(root, *args, *([ "--", path ] if path else []))
    if code != 0 and "unknown revision" in output:
        return "No commits yet; every file is new. Use git_status to see them."
    return (output or "No changes since the last commit.")[:MAX_OUTPUT]


def git_log(root, limit="10"):
    ensure_repo(root)
    try:
        count = max(1, min(int(limit), 50))
    except (TypeError, ValueError):
        count = 10
    code, output = _git(root, "log", f"-{count}", "--pretty=format:%h %ad %s", "--date=short")
    if code != 0:
        return "No commits yet."
    return output or "No commits yet."


def git_commit(root, message):
    """Stage every change in the project and commit it."""
    message = (message or "").strip()
    if not message:
        return "Error: a commit message is required."
    ensure_repo(root)
    _git(root, "add", "-A")
    code, output = _git(root, "commit", "-m", message)
    if code != 0:
        if "nothing to commit" in output or "nothing added" in output:
            return "Nothing to commit; the project has no changes."
        return f"Error: commit failed: {output[-500:]}"
    code, short = _git(root, "rev-parse", "--short", "HEAD")
    return f"Committed {short}: {message.splitlines()[0]}"


GIT_TOOL_ENTRIES = {
    "git_status": (git_status, _definition(
        "git_status", "Show which project files changed since the last commit.")),
    "git_diff": (git_diff, _definition(
        "git_diff", "Show the changes since the last commit, optionally for one file.",
        {"path": "Optional file path relative to the project"})),
    "git_log": (git_log, _definition(
        "git_log", "Show recent commits (newest first).",
        {"limit": "How many commits, default 10"})),
    "git_commit": (git_commit, _definition(
        "git_commit", "Stage all project changes and commit them with a clear message "
        "(what changed and why). Commit after a finished, tested piece of work.",
        {"message": "Commit message, e.g. 'Add power and square root operations'"},
        ["message"])),
}

GIT_READ_TOOLS = ("git_status", "git_diff", "git_log")
GIT_WRITE_TOOLS = ("git_commit",)
