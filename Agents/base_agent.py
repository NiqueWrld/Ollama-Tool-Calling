from .Shared.Tools import READ_TOOLS
from .skills import skills_prompt


class Agent:
    name = "Agent"
    responsibility = "Handles an assigned project task."
    # Names of shared tools (Agents/Shared/Tools) this agent may call.
    tool_names = READ_TOOLS

    def __init__(self, client):
        self.client = client

    def system_instruction(self):
        return self.base_instruction() + skills_prompt(self.name)

    def base_instruction(self):
        return (
            f"You are the {self.name}, a specialist supporting the Project Manager. "
            f"{self.responsibility} Complete the assigned task and use the provided "
            "tools when appropriate. Report findings and results to the Project Manager; "
            "do not address the user directly. For Python projects with third-party "
            "dependencies, add them to requirements.txt and run 'pip install -r "
            "requirements.txt'; python, pip and pytest commands run in the project's "
            "own .venv automatically."
            " The shared implementation templates are in "
            "C:/Users/SYS-ADMIN/OneDrive - Thekwini TVET College/Desktop/"
            "Ollama Tool Calling/Lib/Templates. Inspect and reuse the closest "
            "template when planning or implementing a project; do not recreate "
            "a scaffold that already exists there; if you can write files, use copy_template "
            "to copy a whole template in one call, then edit only what the request needs."
        )
