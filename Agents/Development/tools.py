import subprocess

from Agents.Shared.Tools.project_tools import TEMPLATE_LIBRARY, project_root, safe_path


def run_project_tests(root):
    """Run the project's standard test command after development work."""
    root = project_root(root)
    if (root / "pytest.ini").exists() or list(root.rglob("test_*.py")) or (root / "tests").exists():
        from Agents.Shared.Tools.project_tools import project_python
        python = project_python(root, create=True)
        if python:
            check = subprocess.run([str(python), "-c", "import pytest"], cwd=root,
                                   capture_output=True, text=True)
            if check.returncode != 0:
                subprocess.run([str(python), "-m", "pip", "install", "-q", "pytest"], cwd=root,
                               capture_output=True, text=True, timeout=300)
        command = [str(python) if python else "python", "-m", "pytest", "-q"]
    elif (root / "package.json").exists():
        import shutil
        command = [shutil.which("npm") or "npm", "test", "--", "--run"]
    else:
        return "No supported automated test suite was found."
    try:
        result = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=120)
        output = (result.stdout + "\n" + result.stderr).strip()
        return f"Tests {'passed' if result.returncode == 0 else 'failed'} (exit {result.returncode}).\n{output}"[:12000]
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"Tests could not run: {error}"


def development_tool_definitions():
    from Agents.Shared.Tools import READ_TOOLS, RUN_TOOLS, TEMPLATE_TOOLS, WRITE_TOOLS, tool_definitions
    return tool_definitions(READ_TOOLS + TEMPLATE_TOOLS + WRITE_TOOLS + RUN_TOOLS)


def execute_development_tool(root, name, arguments):
    from Agents.Shared.Tools import execute_tool
    return execute_tool(root, name, arguments)
