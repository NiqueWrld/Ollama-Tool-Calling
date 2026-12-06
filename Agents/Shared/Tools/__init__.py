from .git_tools import GIT_READ_TOOLS, GIT_TOOL_ENTRIES, GIT_WRITE_TOOLS, ensure_repo, git_commit
from .project_tools import (
    READ_TOOLS as _PROJECT_READ_TOOLS,
    RUN_TOOLS,
    TEMPLATE_TOOLS,
    TOOLS,
    WRITE_TOOLS,
    execute_tool,
    tool_definitions,
)

# Register the git tools with the shared tool registry.
TOOLS.update(GIT_TOOL_ENTRIES)

# Every agent can read the project and its git history.
READ_TOOLS = _PROJECT_READ_TOOLS + GIT_READ_TOOLS

__all__ = ["TOOLS", "READ_TOOLS", "TEMPLATE_TOOLS", "WRITE_TOOLS", "RUN_TOOLS",
           "GIT_READ_TOOLS", "GIT_WRITE_TOOLS", "ensure_repo", "git_commit",
           "tool_definitions", "execute_tool"]
