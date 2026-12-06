"""Project tools shared by every specialist agent.

Each agent class lists the tool names it may use in ``tool_names``.
The engine sends only those definitions to the model and refuses any
other tool name the model asks for.
"""

import json
import re
import subprocess
from pathlib import Path

TEMPLATE_LIBRARY = Path(__file__).resolve().parents[3] / "Lib" / "Templates"
MAX_OUTPUT = 12000
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", "dist", "build"}
ALLOWED_COMMANDS = ("npm", "pnpm", "yarn", "npx", "python", "pytest", "pip", "node")
SHELL_CHARS = re.compile(r"[&|;<>`$]")


def project_root(path):
    root = Path(path).resolve()
    if not root.exists():
        root.mkdir(parents=True)
    return root


def safe_path(root, relative):
    base = project_root(root)
    target = (base / (relative or ".")).resolve()
    if target != base and base not in target.parents:
        raise ValueError("Path must stay inside the selected project.")
    return target


def _project_files(folder):
    for path in folder.rglob("*"):
        if path.is_file() and not SKIP_DIRS.intersection(path.parts):
            yield path


# ---- handlers -------------------------------------------------------------

def list_project_files(root, path="."):
    base = project_root(root)
    files = [str(p.relative_to(base)) for p in _project_files(safe_path(root, path))]
    return "\n".join(sorted(files)) or "No files found."


def read_project_file(root, path):
    return safe_path(root, path).read_text(encoding="utf-8")[:MAX_OUTPUT]


def search_project_files(root, pattern, path="."):
    base = project_root(root)
    regex = re.compile(pattern, re.IGNORECASE)
    hits = []
    for file in _project_files(safe_path(root, path)):
        try:
            lines = file.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(lines, 1):
            if regex.search(line):
                hits.append(f"{file.relative_to(base)}:{number}: {line.strip()}")
                if len(hits) >= 200:
                    return "\n".join(hits) + "\n[...more matches]"
    return "\n".join(hits) or "No matches."


def write_project_file(root, path, content):
    target = safe_path(root, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Written: {target.relative_to(project_root(root))}"


def list_templates(root=None):
    return "\n".join(
        str(p.relative_to(TEMPLATE_LIBRARY)) for p in _project_files(TEMPLATE_LIBRARY)
    )


def read_template_file(root, path):
    target = (TEMPLATE_LIBRARY / path).resolve()
    if TEMPLATE_LIBRARY.resolve() not in target.parents:
        raise ValueError("Path must stay inside the template library.")
    return target.read_text(encoding="utf-8")[:MAX_OUTPUT]


def copy_template(root, template, overwrite="false"):
    """Copy a whole template (e.g. 'React-TS') into the project in one step."""
    import shutil
    source = (TEMPLATE_LIBRARY / template).resolve()
    if TEMPLATE_LIBRARY.resolve() not in source.parents or not source.is_dir():
        names = sorted(p.name for p in TEMPLATE_LIBRARY.iterdir() if p.is_dir())
        return f"Error: unknown template '{template}'. Available: {', '.join(names)}"
    base = project_root(root)
    replace = str(overwrite).lower() in ("true", "yes", "1")
    copied, kept = [], []
    for file in _project_files(source):
        relative = file.relative_to(source)
        if str(relative) == "TEMPLATE_GUIDE.md":
            continue
        target = base / relative
        if target.exists() and not replace:
            kept.append(str(relative))
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, target)
        copied.append(str(relative))
    result = f"Copied {len(copied)} files from {template}:\n" + "\n".join(copied)
    if kept:
        result += f"\nKept existing (not overwritten): {', '.join(kept)}"
    # Remember the template, so later agents get its guide automatically.
    (base / ".template").write_text(source.name, encoding="utf-8")
    guide = source / "TEMPLATE_GUIDE.md"
    if guide.exists():
        result += ("\n\nTemplate guide (follow it):\n"
                   + guide.read_text(encoding="utf-8"))
    return result[:MAX_OUTPUT * 2]


def project_python(root, create=False):
    """Path to the project's own .venv Python, creating the venv if asked."""
    import os
    import venv
    environment = project_root(root) / ".venv"
    python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists() and create:
        venv.EnvBuilder(with_pip=True).create(environment)
    return python if python.exists() else None


VENV_PYTHON = re.compile(r"^(\.[\\/])?\.venv[\\/](Scripts|bin)[\\/]python(\.exe)?$", re.IGNORECASE)


def run_project_command(root, command):
    command = command.strip()
    if SHELL_CHARS.search(command):
        return "Command blocked: chaining, redirection and variables are not allowed. Run one command at a time."
    first, _, rest = command.partition(" ")
    if VENV_PYTHON.match(first):
        first = "python"
    if first not in ALLOWED_COMMANDS:
        return "Command blocked. Allowed commands start with: " + ", ".join(ALLOWED_COMMANDS)
    # Python commands always run in the project's own .venv (created on first use),
    # never in the environment the app itself runs in.
    note = ""
    if first in ("python", "pip", "pytest"):
        if rest.strip().startswith("-m venv"):
            return "The project .venv is created automatically; just run python/pip/pytest."
        python = project_python(root, create=True)
        module = {"pip": "-m pip ", "pytest": "-m pytest "}.get(first, "")
        command = f'"{python}" {module}{rest}'.strip()
        note = "(ran in project .venv)\n"
    try:
        result = subprocess.run(command, cwd=project_root(root), shell=True,
                                capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return "Command timed out after 300 seconds."
    return f"Exit code: {result.returncode}\n{note}{result.stdout}\n{result.stderr}"[:MAX_OUTPUT]


def run_project_tests(root):
    from Agents.Development.tools import run_project_tests as run_tests
    return run_tests(root)


# ---- definitions ----------------------------------------------------------

def _definition(name, description, properties=None, required=()):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object",
                       "properties": {k: {"type": "string", "description": v}
                                      for k, v in (properties or {}).items()},
                       "required": list(required)}}}


TOOLS = {
    "list_project_files": (list_project_files, _definition(
        "list_project_files", "List files in the selected project (skips .venv, node_modules, .git).",
        {"path": "Folder inside the project, default '.'"})),
    "read_project_file": (read_project_file, _definition(
        "read_project_file", "Read a text file from the selected project.",
        {"path": "File path relative to the project"}, ["path"])),
    "search_project_files": (search_project_files, _definition(
        "search_project_files", "Search project files for a regex; returns file:line matches.",
        {"pattern": "Regular expression", "path": "Folder to search, default '.'"}, ["pattern"])),
    "list_templates": (list_templates, _definition(
        "list_templates", "List reusable templates in Lib/Templates.")),
    "read_template_file": (read_template_file, _definition(
        "read_template_file", "Read a file from Lib/Templates.",
        {"path": "Path as shown by list_templates"}, ["path"])),
    "write_project_file": (write_project_file, _definition(
        "write_project_file", "Create or replace a text file in the selected project.",
        {"path": "File path relative to the project", "content": "Full file content"},
        ["path", "content"])),
    "copy_template": (copy_template, _definition(
        "copy_template", "Copy a whole template from Lib/Templates (e.g. 'React-TS') into the "
        "project in one call. Use this to start a project instead of writing scaffold files one by one; "
        "existing files are kept unless overwrite is 'true'.",
        {"template": "Template folder name, e.g. 'React-TS'", "overwrite": "'true' to replace existing files"},
        ["template"])),
    "run_project_command": (run_project_command, _definition(
        "run_project_command", "Run one npm/pnpm/yarn/npx/python/pytest/pip/node command in the project.",
        {"command": "The command, e.g. 'pytest -q' or 'npm run build'"}, ["command"])),
    "run_project_tests": (run_project_tests, _definition(
        "run_project_tests", "Detect and run the project's test suite (pytest or npm test).")),
}

# Shared tool sets agents combine in their tool_names.
READ_TOOLS = ("list_project_files", "read_project_file", "search_project_files")
TEMPLATE_TOOLS = ("list_templates", "read_template_file")
WRITE_TOOLS = ("write_project_file", "copy_template")
RUN_TOOLS = ("run_project_command", "run_project_tests")


def tool_definitions(names):
    return [TOOLS[name][1] for name in names if name in TOOLS]


def execute_tool(root, name, arguments, allowed=None):
    if allowed is not None and name not in allowed:
        return f"Error: tool '{name}' is not available to this agent."
    if name not in TOOLS:
        return f"Error: unknown tool '{name}'."
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments or "{}")
        except json.JSONDecodeError as error:
            return f"Error: invalid arguments: {error}"
    try:
        return str(TOOLS[name][0](root, **(arguments or {})))
    except TypeError as error:
        return f"Error: bad arguments for {name}: {error}"
    except (OSError, ValueError, re.error, UnicodeDecodeError) as error:
        return f"Error: {error}"
