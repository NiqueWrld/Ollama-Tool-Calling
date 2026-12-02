
import json
from pathlib import Path
from Core.AIEngine import AIEngine
from Agents.Management.ProjectManager import ProjectManager

ai = AIEngine()

PROJECTS_DIR = Path(__file__).resolve().parent / "Projects"
MAX_TOOL_ROUNDS = 8
DOCUMENTATION_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_document",
            "description": "Read an existing project document before updating it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "enum": list(DOCUMENT_TEMPLATES),
                    }
                },
                "required": ["filename"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_document",
            "description": "Create or replace a project document with its updated content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "enum": list(DOCUMENT_TEMPLATES),
                    },
                    "content": {"type": "string"},
                },
                "required": ["filename", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_document",
            "description": "Update an existing project document with its new content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "enum": list(DOCUMENT_TEMPLATES),
                    },
                    "content": {"type": "string"},
                },
                "required": ["filename", "content"],
            },
        },
    },
]

def select_project():
    if not PROJECTS_DIR.is_dir():
        print(f"No project folders found in: {PROJECTS_DIR}")
        return None

    projects = sorted(
        (path for path in PROJECTS_DIR.iterdir() if path.is_dir()),
        key=lambda path: path.name.casefold(),
    )
    if not projects:
        print(f"No project folders found in: {PROJECTS_DIR}")
        return None

    print("\nAvailable projects:")
    for index, project in enumerate(projects, start=1):
        print(f"{index}. {project.name}")

    while True:
        selection = input("\nWhich project would you like to discuss? ").strip()
        if selection.lower() in {"exit", "quit"}:
            return None

        if selection.isdigit():
            index = int(selection)
            if 1 <= index <= len(projects):
                return projects[index - 1]
        else:
            selected = next(
                (project for project in projects if project.name.casefold() == selection.casefold()),
                None,
            )
            if selected is not None:
                return selected

        print("Please enter a listed project number or folder name.")


def execute_documentation_tool(documentation_tools, name, arguments):
    if not isinstance(arguments, dict):
        return "Error: documentation tool arguments must be an object."

    filename = arguments.get("filename")
    if not isinstance(filename, str):
        return "Error: filename must be a string."

    try:
        if name == "read_document":
            return documentation_tools.read_document(filename)

        if name in {"create_document", "update_document"}:
            content = arguments.get("content")
            if not isinstance(content, str):
                return "Error: document content must be a string."
            if name == "create_document":
                return documentation_tools.create_document(filename, content)
            return documentation_tools.update_document(filename, content)
    except (OSError, ValueError) as error:
        return f"Error: {error}"

    return f"Error: unknown documentation tool: {name}"


def stream_project_manager_response(client, messages, documentation_tools):
    print("\nProject Manager is thinking...", end="", flush=True)
    response_visible = False

    for _ in range(MAX_TOOL_ROUNDS):
        assistant_message = {"role": "assistant", "content": ""}
        stream_error = None

        for chunk in client.chat_with_messages_stream(messages, DOCUMENTATION_TOOLS):
            if "error" in chunk:
                stream_error = chunk["error"]
                break

            streamed_message = chunk.get("message", {})
            content = streamed_message.get("content") or ""
            if content:
                if not response_visible:
                    print("\nProject Manager: ", end="", flush=True)
                    response_visible = True
                print(content, end="", flush=True)
                assistant_message["content"] += content

            tool_calls = streamed_message.get("tool_calls", [])
            if tool_calls:
                assistant_message.setdefault("tool_calls", []).extend(tool_calls)

        if stream_error:
            return None, stream_error

        messages.append(assistant_message)
        tool_calls = assistant_message.get("tool_calls", [])
        if not tool_calls:
            if not assistant_message["content"]:
                return None, "Ollama returned an empty response."
            print()
            return assistant_message["content"], None

        for tool_call in tool_calls:
            function = tool_call.get("function", {})
            name = function.get("name", "")
            arguments = function.get("arguments", {})
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError as error:
                    result = f"Error: invalid arguments for {name}: {error}"
                else:
                    result = execute_documentation_tool(
                        documentation_tools,
                        name,
                        arguments,
                    )
            else:
                result = execute_documentation_tool(
                    documentation_tools,
                    name,
                    arguments,
                )

            if name in {"create_document", "update_document"} or result.startswith("Error:"):
                print(f"\n[Documentation] {result}")
                response_visible = False

            messages.append({
                "role": "tool",
                "tool_name": name,
                "content": result,
            })

    return None, f"Project Manager exceeded {MAX_TOOL_ROUNDS} documentation tool rounds."


def main():

    # Initialise Ollama
    client = OllamaClient(
        model="qwen3:4b"
    )

    # Check Ollama connection
    if not client.is_connected():
        print("Error: Cannot connect to Ollama.")
        return

    selected_project = select_project()
    if selected_project is None:
        return

    documentation_tools = DocumentationTools(selected_project)
    created_documents = documentation_tools.ensure_documents()
    if created_documents:
        print("\nCreated project documents: " + ", ".join(created_documents))

    # Initialise Project Manager
    project_manager = ProjectManager(client)

    print("=" * 50)
    print("       AI SOFTWARE DEVELOPMENT ORGANISATION")
    print("=" * 50)
    print("Project Manager is ready.")
    print("Type 'exit' to end the conversation.")
    print("-" * 50)

    # Conversation history
    messages = [
        {
            "role": "system",
            "content": (
                f"{project_manager.system_instruction()}\n\n"
                f"The selected project is {selected_project.name}. "
                f"Its project folder is {selected_project.resolve()}. "
                "Keep the conversation focused on this project."
            )
        }
    ]

    while True:

        try:
            user_input = input("\nYou: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["exit", "quit"]:
                print("\nProject Manager: Goodbye!")
                break

            message_count = len(messages)
            messages.append({
                "role": "user",
                "content": user_input
            })

            _, error = stream_project_manager_response(
                client,
                messages,
                documentation_tools,
            )
            if error:
                print(f"\nError: {error}")
                del messages[message_count:]
                continue

        except KeyboardInterrupt:
            print("\n\nExiting...")
            break


if __name__ == "__main__":
    main()
