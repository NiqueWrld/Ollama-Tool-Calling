import subprocess
import venv
from pathlib import Path


TEMPLATE_LIBRARY = Path(__file__).resolve().parents[2] / "Lib" / "Templates"


def bootstrap_project(root, request):
    """Create a small initial implementation for explicit start/build requests."""
    text = request.lower()
    root = project_root(root)
    if "python" in text and "calculator" in text:
        files = {
            "calculator.py": "def add(a, b):\n    return a + b\n\ndef subtract(a, b):\n    return a - b\n\ndef multiply(a, b):\n    return a * b\n\ndef divide(a, b):\n    if b == 0:\n        raise ZeroDivisionError('cannot divide by zero')\n    return a / b\n",
            "tests/test_calculator.py": "from calculator import add, subtract, multiply, divide\n\ndef test_operations():\n    assert add(2, 3) == 5\n    assert subtract(5, 2) == 3\n    assert multiply(2, 3) == 6\n    assert divide(6, 2) == 3\n",
            "requirements.txt": "pytest>=8.0\n",
            "README.md": "# Calculator module\n\nRun tests with `pytest`.\n",
        }
    elif "react" in text or "frontend" in text or "calculator" in text:
        files = {
            "package.json": '{\n  "scripts": {"dev": "vite", "build": "vite", "test": "vitest"},\n  "dependencies": {"@vitejs/plugin-react": "latest", "vite": "latest", "react": "latest", "react-dom": "latest"},\n  "devDependencies": {"vitest": "latest"}\n}\n',
            "index.html": '<div id="root"></div><script type="module" src="/src/main.jsx"></script>\n',
            "src/main.jsx": "import React from 'react';\nimport { createRoot } from 'react-dom/client';\nimport './style.css';\n\nfunction App() { return <main><h1>Calculator</h1><p>Initial project created. Development can continue here.</p></main>; }\ncreateRoot(document.getElementById('root')).render(<App />);\n",
            "src/style.css": "body { font-family: sans-serif; margin: 2rem; }\n",
        }
    else:
        return "No starter template matched the request."
    for relative, content in files.items():
        target = safe_path(root, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return "Created starter files: " + ", ".join(files)


def run_project_tests(root):
    """Run the project's standard test command after development work."""
    root = project_root(root)
    if (root / "pytest.ini").exists() or list(root.rglob("test_*.py")) or (root / "tests").exists():
        command = ["python", "-m", "pytest", "-q"]
    elif (root / "package.json").exists():
        command = ["npm", "test", "--", "--run"]
    else:
        return "No supported automated test suite was found."
    try:
        result = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=120)
        output = (result.stdout + "\n" + result.stderr).strip()
        return f"Tests {'passed' if result.returncode == 0 else 'failed'} (exit {result.returncode}).\n{output}"[:12000]
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"Tests could not run: {error}"


def setup_project_environment(root):
    root = project_root(root)
    results = []
    requirements = root / "requirements.txt"
    if requirements.exists():
        environment = root / ".venv"
        if not environment.exists():
            venv.EnvBuilder(with_pip=True).create(environment)
            results.append("Created .venv")
        python = environment / ("Scripts/python.exe" if __import__("os").name == "nt" else "bin/python")
        result = subprocess.run([str(python), "-m", "pip", "install", "-r", str(requirements)], cwd=root, capture_output=True, text=True, timeout=300)
        results.append("Installed Python dependencies" if result.returncode == 0 else f"Python dependency install failed: {result.stderr[-1000:]}")
    if (root / "package.json").exists():
        result = subprocess.run(["npm", "install"], cwd=root, capture_output=True, text=True, timeout=300)
        results.append("Installed Node dependencies" if result.returncode == 0 else f"Node dependency install failed: {result.stderr[-1000:]}")
    return "; ".join(results) if results else "No dependency setup was required."


def project_root(path):
    root = Path(path).resolve()
    if not root.exists():
        root.mkdir(parents=True)
    return root


def safe_path(root, relative):
    target = (project_root(root) / relative).resolve()
    if target != project_root(root) and project_root(root) not in target.parents:
        raise ValueError("Path must stay inside the selected project.")
    return target


def development_tool_definitions():
    return [
        {"type": "function", "function": {"name": "list_project_files", "description": "List files in the selected project.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": []}}},
        {"type": "function", "function": {"name": "read_project_file", "description": "Read a text file from the selected project.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
        {"type": "function", "function": {"name": "write_project_file", "description": "Create or replace a text file in the selected project.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
        {"type": "function", "function": {"name": "list_templates", "description": "List reusable templates in Lib/Templates.", "parameters": {"type": "object", "properties": {}, "required": []}}},
        {"type": "function", "function": {"name": "run_project_command", "description": "Run a development command in the selected project.", "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}},
    ]


def execute_development_tool(root, name, arguments):
    arguments = arguments or {}
    if name == "list_project_files":
        folder = safe_path(root, arguments.get("path", "."))
        return "\n".join(str(p.relative_to(project_root(root))) for p in folder.rglob("*") if p.is_file())
    if name == "read_project_file":
        return safe_path(root, arguments["path"]).read_text(encoding="utf-8")
    if name == "write_project_file":
        target = safe_path(root, arguments["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(arguments["content"], encoding="utf-8")
        return f"Written: {target.relative_to(project_root(root))}"
    if name == "list_templates":
        return "\n".join(str(p.relative_to(TEMPLATE_LIBRARY)) for p in TEMPLATE_LIBRARY.rglob("*") if p.is_file())
    if name == "run_project_command":
        command = arguments["command"].strip()
        allowed = ("npm ", "npm", "pnpm ", "pnpm", "yarn ", "yarn", "python ", "python", "pytest", "pip ", "pip")
        if not command.startswith(allowed):
            return "Command blocked. Allowed commands begin with npm, pnpm, yarn, python, pytest, or pip."
        result = subprocess.run(command, cwd=project_root(root), shell=True, capture_output=True, text=True, timeout=120)
        return f"Exit code: {result.returncode}\n{result.stdout}\n{result.stderr}"[:12000]
    return f"Unknown development tool: {name}"
