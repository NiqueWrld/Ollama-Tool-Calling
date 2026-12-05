import subprocess
import venv

from Agents.Shared.Tools.project_tools import TEMPLATE_LIBRARY, project_root, safe_path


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
        from Agents.Shared.Tools.project_tools import project_python
        python = project_python(root)
        command = [str(python) if python else "python", "-m", "pytest", "-q"]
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


def development_tool_definitions():
    from Agents.Shared.Tools import READ_TOOLS, RUN_TOOLS, TEMPLATE_TOOLS, WRITE_TOOLS, tool_definitions
    return tool_definitions(READ_TOOLS + TEMPLATE_TOOLS + WRITE_TOOLS + RUN_TOOLS)


def execute_development_tool(root, name, arguments):
    from Agents.Shared.Tools import execute_tool
    return execute_tool(root, name, arguments)
