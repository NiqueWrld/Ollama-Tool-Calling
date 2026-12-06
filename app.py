
import json
from datetime import datetime
from flask import Flask, jsonify, render_template, request
from pathlib import Path
from Core.AIEngine import AIEngine

app = Flask(__name__)
ai = AIEngine()

PROJECTS_DIR = Path(__file__).resolve().parent / "Projects"
CONVERSATION_FILE = Path(__file__).resolve().parent / "conversation.json"
MAX_TOOL_ROUNDS = 8
DOCUMENTATION_TOOLS = ai.get_agent_tools("documentation")


def save_conversation(project_name, user_message, assistant_response, messages):
    """Save a readable, cumulative conversation log at the application root."""
    conversations = []
    if CONVERSATION_FILE.exists():
        try:
            stored = json.loads(CONVERSATION_FILE.read_text(encoding="utf-8"))
            if isinstance(stored, list):
                conversations = stored
        except (OSError, json.JSONDecodeError):
            conversations = []

    conversations.append({
        "timestamp": datetime.now().astimezone().isoformat(),
        "project": project_name,
        "user": user_message,
        "project_manager": assistant_response,
        "messages": messages,
        "agent_activity": [],
    })
    CONVERSATION_FILE.write_text(
        json.dumps(conversations, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return len(conversations) - 1


def update_conversation(index, assistant_response, messages):
    if not CONVERSATION_FILE.exists():
        return
    try:
        conversations = json.loads(CONVERSATION_FILE.read_text(encoding="utf-8"))
        conversations[index]["project_manager"] = assistant_response
        conversations[index]["messages"] = messages
        CONVERSATION_FILE.write_text(json.dumps(conversations, indent=2, ensure_ascii=False), encoding="utf-8")
    except (OSError, ValueError, IndexError, KeyError):
        return


LIVE_ACTIVITY = {"running": False, "agents": {}}


def reset_live_activity():
    LIVE_ACTIVITY["running"] = True
    LIVE_ACTIVITY["agents"] = {}


def update_live_activity(agent_name, status, detail=""):
    # Tool events arrive as "<Agent> tool: <tool name>"; show them on the agent's row.
    agent, sep, tool = agent_name.partition(" tool: ")
    if sep:
        if status == "started":
            LIVE_ACTIVITY["agents"][agent] = {"status": "working", "detail": f"using {tool}"}
        return
    LIVE_ACTIVITY["agents"][agent] = {
        "status": "working" if status == "started" else "done",
        "detail": "",
    }


@app.get("/api/conversation")
def load_conversation():
    """Return the latest completed conversation for a project so the page can restore it."""
    name = request.args.get("project", "").strip()
    if not CONVERSATION_FILE.exists() or not name:
        return jsonify(messages=[], timestamp=None)
    try:
        conversations = json.loads(CONVERSATION_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return jsonify(messages=[], timestamp=None)
    for entry in reversed(conversations if isinstance(conversations, list) else []):
        if entry.get("project") == name and entry.get("project_manager"):
            return jsonify(messages=entry.get("messages", []), timestamp=entry.get("timestamp"))
    return jsonify(messages=[], timestamp=None)


# ---- preview: a live page for web apps, a command box for programs ---------
from Core import Preview


def preview_project(data):
    name = (data.get("project") or "").strip()
    project = (PROJECTS_DIR / name).resolve()
    if not name or project.parent != PROJECTS_DIR.resolve() or not project.is_dir():
        return name, None
    return name, project


@app.get("/api/preview")
def preview_info():
    name, project = preview_project(request.args)
    if not project:
        return jsonify(error="Unknown project."), 400
    return jsonify(Preview.detect(project))


@app.post("/api/preview")
def start_preview():
    name, project = preview_project(request.get_json(silent=True) or {})
    if not project:
        return jsonify(error="Unknown project."), 400
    url, error = Preview.start_web(name, project)
    if error:
        return jsonify(error=error), 400
    return jsonify(url=url)


@app.post("/api/preview/run")
def run_preview_command():
    data = request.get_json(silent=True) or {}
    name, project = preview_project(data)
    if not project:
        return jsonify(error="Unknown project."), 400
    result = Preview.run_command(project, data.get("arguments", ""), data.get("stdin", ""))
    return jsonify(result), (400 if "error" in result else 200)


@app.delete("/api/preview")
def end_preview():
    Preview.stop()
    return jsonify(status="stopped")


@app.get("/api/activity")
def live_activity():
    return jsonify(LIVE_ACTIVITY)


def record_agent_activity(index, agent_name, status, detail=""):
    if not CONVERSATION_FILE.exists():
        return
    try:
        conversations = json.loads(CONVERSATION_FILE.read_text(encoding="utf-8"))
        conversations[index].setdefault("agent_activity", []).append({
            "timestamp": datetime.now().astimezone().isoformat(),
            "agent": agent_name,
            "status": status,
            "detail": detail,
        })
        CONVERSATION_FILE.write_text(json.dumps(conversations, indent=2, ensure_ascii=False), encoding="utf-8")
    except (OSError, ValueError, IndexError, KeyError):
        return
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


def project_response(messages, project_path):
    project_manager = ai.get_agent("project_manager")
    documentation_agent = ai.get_agent("documentation", project_path)
    for _ in range(MAX_TOOL_ROUNDS):
        assistant_message = {"role": "assistant", "content": ""}
        for chunk in project_manager.client.chat_with_messages_stream(messages, DOCUMENTATION_TOOLS):
            if "error" in chunk:
                return None, chunk["error"]
            streamed = chunk.get("message", {})
            assistant_message["content"] += streamed.get("content") or ""
            if streamed.get("tool_calls"):
                assistant_message.setdefault("tool_calls", []).extend(streamed["tool_calls"])
        messages.append(assistant_message)
        if not assistant_message.get("tool_calls"):
            return assistant_message["content"], None
        for call in assistant_message["tool_calls"]:
            function = call.get("function", {})
            callback = getattr(ai, "activity_callback", None)
            if callback:
                callback(f"Documentation tool: {function.get('name', '')}", "started", "Project documentation tool invoked.")
            arguments = function.get("arguments", {})
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError as error:
                    result = f"Error: invalid arguments: {error}"
                else:
                    result = execute_documentation_tool(documentation_agent.tools, function.get("name", ""), arguments)
            else:
                result = execute_documentation_tool(documentation_agent.tools, function.get("name", ""), arguments)
            messages.append({"role": "tool", "tool_name": function.get("name", ""), "content": result})
            if callback:
                callback(f"Documentation tool: {function.get('name', '')}", "completed", result[:300])
    return None, f"Exceeded {MAX_TOOL_ROUNDS} documentation tool rounds."


@app.get("/")
def index():
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    projects = sorted((p.name for p in PROJECTS_DIR.iterdir() if p.is_dir()), key=str.casefold)
    team_agents = [
        "Requirements Agent / Business Analyst", "Product Owner", "System Architect",
        "Frontend Developer", "Backend Developer", "Database Engineer", "QA Engineer",
        "Documentation Agent",
    ]
    on_call_agents = [label for label, _ in ai.OPTIONAL_STAGES.values()]
    return render_template("index.html", projects=projects, configuration=ai.get_configuration(), team_agents=team_agents, on_call_agents=on_call_agents)


@app.post("/api/projects")
def create_project():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name or name in {".", ".."} or any(c in '<>:"/\\|?*' or ord(c) < 32 for c in name):
        return jsonify(error="Invalid project name."), 400
    project = PROJECTS_DIR / name
    try:
        project.mkdir(parents=True)
    except FileExistsError:
        return jsonify(error="That project already exists."), 409
    # Every project is its own git repository, starting with the blank documents.
    from Agents.Shared.Tools import ensure_repo, git_commit
    ai.get_agent("documentation", project).tools.ensure_documents()
    ensure_repo(project)
    git_commit(project, "Create project with starter documents")
    return jsonify(name=name), 201


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    name, user_message = (data.get("project") or "").strip(), (data.get("message") or "").strip()
    if not name or not user_message:
        return jsonify(error="A project and message are required."), 400
    project = (PROJECTS_DIR / name).resolve()
    if project.parent != PROJECTS_DIR.resolve():
        return jsonify(error="Invalid project."), 400
    project.mkdir(parents=True, exist_ok=True)
    project_manager = ai.get_agent("project_manager")
    documentation = ai.get_agent("documentation", project)
    documentation.tools.ensure_documents()
    messages = data.get("messages") or [{"role": "system", "content": f"{project_manager.system_instruction()}\n\nSelected project: {name}."}]
    messages.append({"role": "user", "content": user_message})
    conversation_index = save_conversation(name, user_message, None, messages)
    reset_live_activity()

    def on_activity(agent, status, detail=""):
        update_live_activity(agent, status, detail)
        record_agent_activity(conversation_index, agent, status, detail)

    ai.activity_callback = on_activity
    try:
        context = ai.prepare_team_context(user_message, project)
    finally:
        LIVE_ACTIVITY["running"] = False
    if context:
        messages.append({"role": "system", "content": context})
    response, error = project_response(messages, project)
    if error:
        return jsonify(error=error), 502
    documentation.record_meeting_minutes(user_message, response)
    documentation.tools.update_progress(
        user_message,
        response,
        planned_agents=[
            "Requirements Agent / Business Analyst",
            "Product Owner",
            "System Architect",
            "Frontend Developer",
            "Backend Developer",
            "Database Engineer",
            "QA Engineer",
        ],
    )
    update_conversation(conversation_index, response, messages)
    return jsonify(response=response, messages=messages)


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
            documentation_tools.update_progress(
                user_input,
                assistant_response,
                planned_agents=[
                    "Requirements Agent / Business Analyst",
                    "Product Owner",
                    "System Architect",
                    "Frontend Developer",
                    "Backend Developer",
                    "Database Engineer",
                    "QA Engineer",
                ],
            )
            print(f"\n[Documentation] {minutes_result}")

        except KeyboardInterrupt:
            print("\n\nExiting...")
            break


if __name__ == "__main__":
    # Agents write .py files into Projects/; don't let the reloader restart the
    # server (and drop the running request) when they do.
    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000,
        exclude_patterns=[str(PROJECTS_DIR / "*")],
    )
