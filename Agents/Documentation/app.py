from Agents.base_agent import Agent
from .Tools.documentation_tools import (
    DOCUMENT_TEMPLATES,
    DocumentationTools,
)

class DocumentationAgent(Agent):
    name = "Documentation Agent"
    responsibility = "Maintains project documentation."

    def __init__(self, client=None, project_path=None):
        super().__init__(client) if client is not None else None
        self.tools = DocumentationTools(project_path) if project_path else None

    @staticmethod
    def tool_definitions():
        filenames = list(DOCUMENT_TEMPLATES)
        return [
            {
                "type": "function",
                "function": {
                    "name": "read_document",
                    "description": "Read an existing project document.",
                    "parameters": {
                        "type": "object",
                        "properties": {"filename": {"type": "string", "enum": filenames}},
                        "required": ["filename"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "create_document",
                    "description": "Create or replace a project document.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filename": {"type": "string", "enum": filenames},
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
                    "description": "Update an existing project document.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filename": {"type": "string", "enum": filenames},
                            "content": {"type": "string"},
                        },
                        "required": ["filename", "content"],
                    },
                },
            },
        ]

    def execute_tool(self, name, arguments):
        if self.tools is None:
            return "Error: documentation tools have no selected project."
        if not isinstance(arguments, dict):
            return "Error: documentation tool arguments must be an object."

        filename = arguments.get("filename")
        if not isinstance(filename, str):
            return "Error: filename must be a string."

        try:
            if name == "read_document":
                return self.tools.read_document(filename)
            if name in {"create_document", "update_document"}:
                content = arguments.get("content")
                if not isinstance(content, str):
                    return "Error: document content must be a string."
                if name == "create_document":
                    return self.tools.create_document(filename, content)
                return self.tools.update_document(filename, content)
        except (OSError, ValueError) as error:
            return f"Error: {error}"

        return f"Error: unknown documentation tool: {name}"

    def record_meeting_minutes(self, user_message, project_manager_response):
        if self.tools is None:
            return "Error: documentation tools have no selected project."
        if not isinstance(user_message, str) or not isinstance(project_manager_response, str):
            return "Error: meeting minutes require text messages."
        return self.tools.record_meeting_minutes(
            user_message,
            project_manager_response,
        )

    def project_status_context(self):
        if self.tools is None:
            return "No project documentation is available."

        filenames = (
            "PROJECT_BRIEF.md",
            "REQUIREMENTS.md",
            "USER_STORIES.md",
            "TECHNICAL_SPEC.md",
            "PROJECT_PLAN.md",
            "DECISIONS.md",
        )
        sections = []
        for filename in filenames:
            sections.append(
                f"### {filename}\n{self.tools.read_document(filename)}"
            )
        return "Current project documentation:\n\n" + "\n\n".join(sections)
