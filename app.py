
import json
from pathlib import Path
from Core.AIEngine import AIEngine

ai = AIEngine()

print(ai.get_configuration())

PROJECTS_DIR = Path(__file__).resolve().parent / "Projects"
MAX_TOOL_ROUNDS = 8
DOCUMENTATION_TOOLS = ai.get_agent_tools("documentation")

def select_project():
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)

    projects = sorted(
        (path for path in PROJECTS_DIR.iterdir() if path.is_dir()),
        key=lambda path: path.name.casefold(),
    )

    print("\nAvailable projects:")
    for index, project in enumerate(projects, start=1):
        print(f"{index}. {project.name}")
    print("0. Create a new project")

    while True:
        selection = input("\nWhich project would you like to discuss? ").strip()
        if selection.lower() in {"exit", "quit"}:
            return None

        if selection.lower() in {"0", "create", "new"}:
            project_name = input("Enter the new project name: ").strip()
            if project_name.lower() in {"exit", "quit"}:
                return None

            invalid_chars = set('<>:"/\\|?*')
            if (
                not project_name
                or project_name in {".", ".."}
                or any(char in invalid_chars or ord(char) < 32 for char in project_name)
            ):
                print("Please enter a valid project folder name.")
                continue

            new_project = PROJECTS_DIR / project_name
            if new_project.exists():
                print("That project folder already exists. Please choose another name.")
                continue

            try:
                new_project.mkdir()
            except OSError as error:
                print(f"Could not create project: {error}")
                continue

            print(f"Created project: {new_project.name}")
            return new_project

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

    # Initialise Project Manager through the AI engine
    project_manager = ai.get_agent("project_manager")
    client = project_manager.client

    # Check Ollama connection
    if not client.is_connected():
        print("Error: Cannot connect to Ollama.")
        return

    selected_project = select_project()
    if selected_project is None:
        return

    documentation_agent = ai.get_agent("documentation", selected_project)
    documentation_tools = documentation_agent.tools
    created_documents = documentation_tools.ensure_documents()
    if created_documents:
        print("\nCreated project documents: " + ", ".join(created_documents))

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

            try:
                workflow_context = ai.prepare_team_context(
                    user_input,
                    selected_project,
                )
            except (RuntimeError, ValueError) as error:
                print(f"\nWorkflow error: {error}")
                del messages[message_count:]
                continue

            status_context = documentation_agent.project_status_context()
            messages.append({
                "role": "system",
                "content": (
                    "DOCUMENTATION STATUS SNAPSHOT:\n"
                    f"{status_context}\n\n"
                    "Use this snapshot as the factual source for progress and status."
                )
            })
            if workflow_context:
                messages.append({
                    "role": "system",
                    "content": workflow_context,
                })

            assistant_response, error = stream_project_manager_response(
                client,
                messages,
                documentation_tools,
            )
            if error:
                print(f"\nError: {error}")
                del messages[message_count:]
                continue

            minutes_result = documentation_agent.record_meeting_minutes(
                user_input,
                assistant_response,
            )
            print(f"\n[Documentation] {minutes_result}")

        except KeyboardInterrupt:
            print("\n\nExiting...")
            break


if __name__ == "__main__":
    main()
