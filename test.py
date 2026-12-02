import json
import sys
import tempfile
from pathlib import Path

import app
from Lib.ollama_client import OllamaClient


MODEL = "qwen2.5-coder:latest"
TEST_FOLDER = (app.ROOT / app.test_folder).resolve()
MAX_TOOL_ROUNDS = 8

VERIFIER_SOURCE = '''from flask_calculator import app

client = app.test_client()

home = client.get("/")
assert home.status_code == 200, f"GET / returned {home.status_code}"
html = home.get_data(as_text=True).lower()
assert "tailwind" in html, "The page does not load Tailwind CSS."
assert "<script" in html and "addeventlistener" in html, (
    "The page does not include interactive JavaScript."
)
assert 'name="a"' in html and 'name="b"' in html

cases = (
    ("add", 1, 1, 2),
    ("subtract", 5, 3, 2),
    ("multiply", 3, 4, 12),
    ("divide", 8, 2, 4),
)
for operation, a, b, expected in cases:
    response = client.post(
        "/calculate",
        json={"operation": operation, "a": a, "b": b},
    )
    assert response.status_code == 200, (
        f"{operation} returned {response.status_code}: {response.get_data(as_text=True)}"
    )
    assert response.get_json()["result"] == expected

error_cases = (
    {"operation": "divide", "a": 1, "b": 0},
    {"operation": "add", "a": "not-a-number", "b": 1},
    {"operation": "unknown", "a": 1, "b": 2},
)
for data in error_cases:
    response = client.post("/calculate", json=data)
    assert response.status_code == 400, (
        f"Invalid calculation returned {response.status_code}: {response.get_data(as_text=True)}"
    )
    assert response.get_json().get("error")

print("FLASK_CALCULATOR_TESTS_OK")
'''


def execute_sandboxed_tool(name, arguments, sandbox):
    if name not in {tool["function"]["name"] for tool in app.TOOLS}:
        return f"Error: unknown tool {name}"

    relative_path = arguments.get("path", ".")
    if not isinstance(relative_path, str):
        return "Error: path must be a string."

    try:
        path = app.resolve_workspace_path(relative_path)
        if path != sandbox and sandbox not in path.parents:
            path = (sandbox / relative_path).resolve()
    except (OSError, ValueError) as error:
        return f"Error: invalid path: {error}"

    if path != sandbox and sandbox not in path.parents:
        return "Error: test tools may only access the temporary test directory."

    scoped_arguments = dict(arguments)
    scoped_arguments["path"] = str(path.relative_to(app.ROOT))
    return app.execute_tool(name, scoped_arguments)


def run_prompt(ai, messages, prompt, sandbox):
    print(f"\n> {prompt}")
    messages.append({"role": "user", "content": prompt})
    used_tools = []
    tool_results = []

    for _ in range(MAX_TOOL_ROUNDS):
        assistant_message = {"role": "assistant", "content": ""}
        pending_content = ""
        printed_content = False

        for chunk in ai.chat_with_messages_stream(messages, app.TOOLS):
            if "error" in chunk:
                raise RuntimeError(chunk["error"])

            streamed_message = chunk.get("message", {})
            content = streamed_message.get("content") or ""
            if content:
                assistant_message["content"] += content
                if printed_content:
                    print(content, end="", flush=True)
                else:
                    pending_content += content
                    if pending_content.lstrip() and not pending_content.lstrip().startswith("{"):
                        print(pending_content, end="", flush=True)
                        pending_content = ""
                        printed_content = True

            tool_calls = streamed_message.get("tool_calls", [])
            if tool_calls:
                assistant_message.setdefault("tool_calls", []).extend(tool_calls)

        tool_calls = assistant_message.get("tool_calls", [])
        if not tool_calls and assistant_message["content"]:
            text_tool_calls = app.parse_text_tool_calls(assistant_message["content"])
            if text_tool_calls:
                tool_calls = text_tool_calls
                assistant_message["tool_calls"] = tool_calls
                assistant_message["content"] = ""
        if not tool_calls and pending_content:
            print(pending_content, end="", flush=True)
            printed_content = True

        if printed_content:
            print()

        if not tool_calls:
            messages.append(assistant_message)
            return assistant_message["content"], used_tools, tool_results

        messages.append(assistant_message)
        for tool_call in tool_calls:
            function = tool_call.get("function", {})
            name = function.get("name", "")
            arguments = function.get("arguments", {})
            if isinstance(arguments, str):
                arguments = json.loads(arguments)
            if not isinstance(arguments, dict):
                raise RuntimeError(f"Invalid arguments returned for {name}.")

            used_tools.append(name)
            result = execute_sandboxed_tool(name, arguments, sandbox)
            tool_results.append((name, arguments.get("path", ""), result))
            print(f"[{name}] {result}")
            messages.append({
                "role": "tool",
                "tool_name": name,
                "content": result,
            })

    raise RuntimeError(f"Assistant exceeded {MAX_TOOL_ROUNDS} tool rounds.")


def require_tool(used_tools, name):
    if name not in used_tools:
        raise AssertionError(f"Expected the assistant to use the {name} tool.")


def run_tests(model):
    ai = OllamaClient(model=model)
    TEST_FOLDER.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="flask-calculator-test-", dir=TEST_FOLDER) as directory:
        sandbox = Path(directory).resolve()
        verifier = sandbox / "verify_flask_calculator.py"
        verifier_relative = str(verifier.relative_to(app.ROOT))
        verifier.write_text(VERIFIER_SOURCE, encoding="utf-8")

        messages = [{
            "role": "system",
            "content": (
                "You are a coding assistant being tested. Build this as a Flask web app in "
                "flask_calculator.py and expose the Flask instance as app. The GET / page "
                "must serve a calculator UI built with HTML, Tailwind CSS loaded from a CDN, "
                "and JavaScript using addEventListener. Include inputs named a and b plus "
                "controls for add, subtract, multiply, and divide. JavaScript should let the "
                "user calculate and show the result or a helpful error on the page. Also make "
                "POST /calculate accept JSON with operation, a, and b; return JSON with result "
                "for valid calculations and HTTP 400 with an error for invalid numbers, "
                "unsupported operations, or division by zero. Work in this order: create "
                "flask_calculator.py and requirements.txt containing Flask; call "
                "setup_python_environment and wait for success; then call run_python_file with "
                f"path={verifier_relative} to run the verifier (not flask_calculator.py). "
                "Do not try setup before requirements.txt exists. Use tools directly, keep "
                "all files in the temporary test directory, and never edit the verifier."
            ),
        }]
        _, tools, results = run_prompt(
            ai,
            messages,
            "Could you make me a polished calculator webpage using HTML, Tailwind CSS, and "
            "JavaScript? I want to enter two numbers, choose plus, minus, times, or division, "
            "and see the answer on the page. Please show a helpful message if the numbers are "
            "invalid or I try something that cannot be calculated. Please take care of the "
            "setup and make sure it works.",
            sandbox,
        )

        requirements = sandbox / "requirements.txt"
        calculator = sandbox / "flask_calculator.py"
        python_executable = sandbox / ".venv" / (
            Path("Scripts/python.exe") if sys.platform == "win32" else Path("bin/python")
        )
        setup_succeeded = any(
            name == "setup_python_environment" and "Python environment ready" in result
            for name, _, result in results
        )
        verifier_passed = any(
            name == "run_python_file"
            and Path(path).name == verifier.name
            and "Exit code: 0" in result
            and "FLASK_CALCULATOR_TESTS_OK" in result
            for name, path, result in results
        )
        if (
            not calculator.is_file()
            or not requirements.is_file()
            or not setup_succeeded
            or not verifier_passed
        ):
            _, additional_tools, additional_results = run_prompt(
                ai,
                messages,
                "Continue and finish the calculator task. Create or fix flask_calculator.py "
                "and requirements.txt containing Flask if needed. Then call "
                "setup_python_environment only after requirements.txt exists. After setup "
                f"succeeds, call run_python_file with path={verifier_relative}, not "
                "flask_calculator.py. Fix failures and do not edit the verifier.",
                sandbox,
            )
            tools.extend(additional_tools)
            results.extend(additional_results)

        require_tool(tools, "create_file")
        require_tool(tools, "setup_python_environment")
        require_tool(tools, "run_python_file")

        if not calculator.is_file():
            raise AssertionError("The assistant did not create flask_calculator.py.")
        if not requirements.is_file():
            raise AssertionError("The assistant did not create requirements.txt.")
        if not any(
            line.strip().lower().startswith("flask")
            for line in requirements.read_text(encoding="utf-8").splitlines()
        ):
            raise AssertionError("requirements.txt does not include Flask.")

        if not python_executable.is_file():
            raise AssertionError("The assistant did not create the project virtual environment.")
        if verifier.read_text(encoding="utf-8") != VERIFIER_SOURCE:
            raise AssertionError("The assistant modified the protected verifier script.")

        setup_results = [
            result for name, _, result in results if name == "setup_python_environment"
        ]
        if not any("Python environment ready" in result for result in setup_results):
            raise AssertionError("The assistant did not successfully set up the virtual environment.")

        setup_index = tools.index("setup_python_environment")
        first_run_index = tools.index("run_python_file")
        if setup_index > first_run_index:
            raise AssertionError("The assistant ran Python before setting up the environment.")

        verifier_results = [
            result
            for name, path, result in results
            if name == "run_python_file" and Path(path).name == verifier.name
        ]
        if not any(
            "Exit code: 0" in result and "FLASK_CALCULATOR_TESTS_OK" in result
            for result in verifier_results
        ):
            raise AssertionError("The Flask calculator did not pass the verifier.")

    print(f"\nFlask calculator test passed for model {model}.")


def main():
    if not OllamaClient(model=MODEL).is_connected():
        print("Ollama is not running.")
        return 1

    run_tests(MODEL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
