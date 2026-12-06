"""Preview a project the way its type needs.

- node:    package.json -> its dev server (npm run dev / vite), shown in the page.
- flask:   a Python file that creates Flask(...) -> flask run, shown in the page.
- static:  index.html without package.json -> a simple file server, shown in the page.
- command: other Python programs -> run the entry file with the arguments you type.

One web preview runs at a time, always on PREVIEW_PORT.
"""

import re
import shlex
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

PREVIEW_PORT = 5173
SKIP = {".venv", "venv", "node_modules", ".git", "__pycache__", "dist", "build"}
_state = {"project": None, "process": None, "log": None}


def _python_files(root):
    return sorted(p for p in root.glob("*.py")
                  if not p.name.startswith("test_") and p.name != "conftest.py")


def detect(root):
    """Return {'kind': ..., 'entry': ..., 'label': ...} for a project folder."""
    root = Path(root)
    if (root / "package.json").exists():
        return {"kind": "node", "entry": "package.json", "label": "Web app (Node)"}
    files = _python_files(root)
    for file in files:
        text = file.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"\bFlask\s*\(", text):
            return {"kind": "flask", "entry": file.name, "label": "Web app (Flask)"}
    if (root / "index.html").exists():
        return {"kind": "static", "entry": "index.html", "label": "Web page (HTML)"}
    preferred = ("main.py", "cli.py", "app.py", "run.py", "__main__.py")
    for name in preferred:
        if (root / name).exists():
            return {"kind": "command", "entry": name, "label": "Command-line program"}
    for file in files:
        if "__main__" in file.read_text(encoding="utf-8", errors="ignore"):
            return {"kind": "command", "entry": file.name, "label": "Command-line program"}
    if files:
        return {"kind": "command", "entry": files[0].name, "label": "Python program"}
    return {"kind": "none", "entry": "", "label": "Nothing to preview yet"}


def project_python(root):
    """The project's own .venv Python (created if missing), with requirements installed."""
    from Agents.Shared.Tools.project_tools import project_python as venv_python
    python = venv_python(root, create=True)
    requirements = Path(root) / "requirements.txt"
    if python and requirements.exists():
        subprocess.run([str(python), "-m", "pip", "install", "-q", "-r", "requirements.txt"],
                       cwd=root, capture_output=True, text=True, timeout=600)
    return str(python) if python else sys.executable


def _port_open(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


# Survives app reloads, so a preview server left by an earlier run can still be stopped.
PID_FILE = Path(__file__).resolve().parent / ".preview.pid"


def _kill(pid):
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
    else:
        import os
        import signal
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass


def stop():
    process = _state.get("process")
    if process and process.poll() is None:
        _kill(process.pid)
    if PID_FILE.exists():
        try:
            _kill(int(PID_FILE.read_text().strip()))
        except ValueError:
            pass
        PID_FILE.unlink(missing_ok=True)
    if _state.get("log"):
        _state["log"].close()
    _state.update(project=None, process=None, log=None)


def start_web(name, root):
    """Start the web preview for a project. Returns (url, error)."""
    root = Path(root)
    info = detect(root)
    url = f"http://127.0.0.1:{PREVIEW_PORT}/"
    process = _state.get("process")
    if _state["project"] == name and process and process.poll() is None:
        return url, None
    stop()
    # Give the old server a moment to free the port.
    for _ in range(20):
        if not _port_open(PREVIEW_PORT):
            break
        time.sleep(0.25)

    port = str(PREVIEW_PORT)
    if info["kind"] == "node":
        npm = shutil.which("npm") or "npm"
        if not (root / "node_modules").exists():
            install = subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=root,
                                     capture_output=True, text=True, timeout=600)
            if install.returncode != 0:
                return None, "npm install failed:\n" + (install.stdout + install.stderr)[-1500:]
        command = [npm, "exec", "--", "vite", "--host", "127.0.0.1", "--port", port, "--strictPort"]
    elif info["kind"] == "flask":
        module = info["entry"][:-3]
        command = [project_python(root), "-m", "flask", "--app", module, "run",
                   "--host", "127.0.0.1", "--port", port]
    elif info["kind"] == "static":
        command = [sys.executable, "-m", "http.server", port, "--bind", "127.0.0.1"]
    else:
        return None, f"{info['label']}: there is no web page to show. Use the command box instead."

    log = open(root / ".preview.log", "w", encoding="utf-8")
    # Don't pass on this app's own Flask/Werkzeug settings: a child Flask server would
    # otherwise try to reuse this server's socket.
    import os
    env = {k: v for k, v in os.environ.items() if not k.startswith(("WERKZEUG_", "FLASK_"))}
    process = subprocess.Popen(command, cwd=root, stdout=log, stderr=subprocess.STDOUT, env=env)
    _state.update(project=name, process=process, log=log)
    PID_FILE.write_text(str(process.pid))
    for _ in range(90):
        if process.poll() is not None:
            stop()
            tail = (root / ".preview.log").read_text(encoding="utf-8", errors="replace")[-1500:]
            return None, "The preview server stopped:\n" + tail
        if _port_open(PREVIEW_PORT):
            return url, None
        time.sleep(0.5)
    return None, "The preview server did not start within 45 seconds."


def run_command(root, arguments="", stdin=""):
    """Run a command-line project's entry file once and return its output."""
    root = Path(root)
    info = detect(root)
    if info["kind"] != "command":
        return {"error": f"{info['label']}: use the web preview instead."}
    try:
        args = shlex.split(arguments or "", posix=True)
    except ValueError as error:
        return {"error": f"Could not read the arguments: {error}"}
    python = project_python(root)
    shown = " ".join(["python", info["entry"], *[shlex.quote(a) for a in args]])
    try:
        import os
        env = {k: v for k, v in os.environ.items() if not k.startswith(("WERKZEUG_", "FLASK_"))}
        result = subprocess.run([python, info["entry"], *args], cwd=root, input=stdin or "", env=env,
                                capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return {"command": shown, "exit_code": None,
                "output": "Stopped after 30 seconds (is the program waiting for more input?)."}
    return {"command": shown, "exit_code": result.returncode,
            "output": (result.stdout + result.stderr)[-8000:] or "(no output)"}
