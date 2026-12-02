from Lib.ollama_client import OllamaClient
import subprocess
from pathlib import Path


ROOT = Path.cwd().resolve()

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_file",
            "description": "Create a new file in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path inside the workspace."},
                    "content": {"type": "string", "description": "Complete file content."},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace all content in an existing workspace file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path inside the workspace."},
                    "content": {"type": "string", "description": "Complete new file content."},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "Delete a file inside the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative file path inside the workspace."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files in a workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative directory, or '.' for root."},
                },
                "required": [],
            },
        },
    },
]


def resolve_workspace_path(relative_path):
    path = (ROOT / relative_path).resolve()
    if path != ROOT and ROOT not in path.parents:
        raise ValueError("Path is outside the workspace.")
    return path


def execute_tool(name, arguments):
    try:
        if name == "add_file":
            path = resolve_workspace_path(arguments["path"])
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                return f"Error: {arguments['path']} already exists."
            path.write_text(arguments["content"], encoding="utf-8")
            return f"Created {arguments['path']}."

        if name == "edit_file":
            path = resolve_workspace_path(arguments["path"])
            if not path.is_file():
                return f"Error: {arguments['path']} does not exist."
            path.write_text(arguments["content"], encoding="utf-8")
            return f"Updated {arguments['path']}."

        if name == "delete_file":
            path = resolve_workspace_path(arguments["path"])
            if not path.is_file():
                return f"Error: {arguments['path']} does not exist."
            path.unlink()
            return f"Deleted {arguments['path']}."

        if name == "list_files":
            path = resolve_workspace_path(arguments.get("path", "."))
            if not path.is_dir():
                return f"Error: {arguments.get('path', '.')} is not a directory."
            files = [
                str(item.relative_to(ROOT))
                for item in sorted(path.rglob("*"))
                if item.is_file() and ".git" not in item.parts and ".venv" not in item.parts
            ]
            return "\n".join(files[:200]) if files else "No files found."

        return f"Error: unknown tool {name}"
    except (KeyError, OSError, ValueError) as error:
        return f"Error: {error}"


def choose_model():
    try:
        models = OllamaClient.list_models()
    except FileNotFoundError as error:
        print(f"Could not find Ollama: {error}")
        return None
    except subprocess.CalledProcessError as error:
        print(f"Could not list Ollama models: {error}")
        return None

    if not models:
        print("No Ollama models are installed.")
        return None

    print("Available models:")
    for index, model in enumerate(models, start=1):
        print(f"{index}. {model}")

    while True:
        choice = input("Choose a model number (or enter its name): ").strip()
        if choice.isdigit():
            index = int(choice)
            if 1 <= index <= len(models):
                return models[index - 1]
        elif choice in models:
            return choice
        print("Invalid model choice.")


def main():
    ai = OllamaClient(model="")
    if not ai.is_connected():
        print("Ollama is not running!")
        return

    model = choose_model()
    if not model:
        return

    ai.model = model
    print(f"\nCode mode enabled with {model}")
    print("Type 'exit' or 'quit' to stop.\n")

    system_prompt = (
        "You are an expert programming assistant. "
        "Return direct, correct code solutions and concise explanations. "
        "When the user asks you to create, edit, or delete project files, use the provided tools."
    )
    messages = [{"role": "system", "content": system_prompt}]

    while True:
        message = input("Code> ").strip()
        if message.lower() in {"exit", "quit"}:
            break
        if not message:
            continue

        messages.append({"role": "user", "content": message})

        for _ in range(8):
            response = ai.chat_with_messages(messages, TOOLS)
            if "error" in response:
                print(response["error"])
                break

            assistant_message = response["message"]
            tool_calls = assistant_message.get("tool_calls", [])

            if not tool_calls:
                content = assistant_message.get("content", "")
                print(content)
                messages.append(assistant_message)
                break

            messages.append(assistant_message)
            for tool_call in tool_calls:
                function = tool_call.get("function", {})
                name = function.get("name", "")
                arguments = function.get("arguments", {})
                if isinstance(arguments, str):
                    import json
                    arguments = json.loads(arguments)
                result = execute_tool(name, arguments)
                print(result)
                messages.append({
                    "role": "tool",
                    "tool_name": name,
                    "content": result,
                })


if __name__ == "__main__":
    main()
