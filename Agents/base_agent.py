class Agent:
    name = "Agent"
    responsibility = "Handles an assigned project task."

    def __init__(self, client):
        self.client = client

    def system_instruction(self):
        return (
            f"You are the {self.name}, a specialist supporting the Project Manager. "
            f"{self.responsibility} Complete the assigned task and use the provided "
            "tools when appropriate. Report findings and results to the Project Manager; "
            "do not address the user directly. For Python projects with third-party "
            "dependencies, add them to requirements.txt, create a project-local .venv, "
            "and use setup_python_environment before running the project or its tests."
        )
