
class AIEngine:

    TEMPLATE_LIBRARY = (
        "C:/Users/SYS-ADMIN/OneDrive - Thekwini TVET College/Desktop/"
        "Ollama Tool Calling/Lib/Templates"
    )

    # Select AI provider: "ollama" or "gemini"
    PROVIDER = "ollama"

    # Agent model assignments
    AGENT_MODELS = {
        "project_manager": {
            "ollama": "qwen3:4b",
            "gemini": "gemini-3.5-flash-lite"
        },

        "documentation": {
            "ollama": "qwen2.5-coder:latest",
            "gemini": "gemini-3.5-flash-lite"
        },

        "developer": {
            "ollama": "qwen2.5-coder:latest",
            "gemini": "gemini-3.5-flash-lite"
        }
    }

    def __init__(self):

        self.provider = self.PROVIDER.lower()
        self.clients = {}
        self.agents = {}

        if self.provider not in ["ollama", "gemini"]:
            raise ValueError("Invalid AI provider.")

    def get_client(self, agent_name):

        if agent_name not in self.AGENT_MODELS:
            raise ValueError(
                f"No model configuration for agent: {agent_name}"
            )

        if agent_name not in self.clients:

            model = self.AGENT_MODELS[agent_name][self.provider]

            if self.provider == "ollama":
                from .Clients.Ollama import OllamaClient
                client = OllamaClient(model=model)

            else:
                from .Clients.Gemini import GeminiClient
                client = GeminiClient(model=model)

            self.clients[agent_name] = client

        return self.clients[agent_name]

    def get_agent(self, agent_name, project_path=None):
        cache_key = (agent_name, str(project_path) if project_path else None)
        if cache_key in self.agents:
            return self.agents[cache_key]

        if agent_name not in {
            "project_manager",
            "documentation",
            "scrum_master",
            "business_analyst",
            "product_owner",
            "system_architect",
            "frontend_developer",
            "backend_developer",
            "database_engineer",
            "qa_engineer",
        }:
            raise ValueError(f"No agent implementation for: {agent_name}")

        client_name = (
            agent_name
            if agent_name in {"project_manager", "documentation"}
            else "developer"
        )
        client = self.get_client(client_name)

        if agent_name == "project_manager":
            from Agents.Management.ProjectManager import ProjectManager
            agent = ProjectManager(client)
        elif agent_name == "documentation":
            from Agents.Documentation import DocumentationAgent
            agent = DocumentationAgent(client, project_path)
        elif agent_name == "scrum_master":
            from Agents.Management.ScrumMaster import ScrumMasterAgent
            agent = ScrumMasterAgent(client)
        elif agent_name == "business_analyst":
            from Agents.business_analyst_agent import BusinessAnalystAgent
            agent = BusinessAnalystAgent(client)
        elif agent_name == "product_owner":
            from Agents.product_owner_agent import ProductOwnerAgent
            agent = ProductOwnerAgent(client)
        elif agent_name == "system_architect":
            from Agents.system_architect_agent import SystemArchitectAgent
            agent = SystemArchitectAgent(client)
        elif agent_name == "frontend_developer":
            from Agents.Development.Frontend.app import FrontendDeveloperAgent
            agent = FrontendDeveloperAgent(client)
        elif agent_name == "backend_developer":
            from Agents.Development.Backend.app import BackendDeveloperAgent
            agent = BackendDeveloperAgent(client)
        elif agent_name == "database_engineer":
            from Agents.Development.Database.app import DatabaseEngineerAgent
            agent = DatabaseEngineerAgent(client)
        else:
            from Agents.qa_engineer_agent import QAEngineerAgent
            agent = QAEngineerAgent(client)

        if client_name == "developer":
            from Agents.Development.tools import development_tool_definitions
            agent.tools = development_tool_definitions()
        self.agents[cache_key] = agent
        return agent

    def prepare_team_context(self, user_message, project_path):
        project_manager = self.get_agent("project_manager")
        if not project_manager.should_delegate(user_message):
            return None

        documentation_agent = self.get_agent("documentation", project_path)
        previous_findings = documentation_agent.project_status_context()
        stages = (
            (
                "business_analyst",
                "Requirements Agent / Business Analyst",
                "Clarify the client's needs, separate confirmed requirements "
                "from unknowns, and identify any essential questions.",
            ),
            (
                "product_owner",
                "Product Owner",
                "Prioritize the confirmed needs and explain the value and order "
                "of the requested work.",
            ),
            (
                "system_architect",
                "System Architect",
                "Recommend a suitable high-level approach, using plain language "
                "and noting risks or important decisions.",
            ),
            (
                "frontend_developer",
                "Frontend Developer",
                "Identify the user-facing work and practical implementation steps.",
            ),
            (
                "backend_developer",
                "Backend Developer",
                "Identify the application logic and service work required.",
            ),
            (
                "database_engineer",
                "Database Engineer",
                "Identify any data storage changes and related considerations.",
            ),
            (
                "qa_engineer",
                "QA Engineer",
                "Define how the requested work should be checked and what "
                "successful completion means.",
            ),
        )
        reports = []
        for agent_name, stage_name, objective in stages:
            agent = self.get_agent(agent_name)
            callback = getattr(self, "activity_callback", None)
            if callback:
                callback(stage_name, "started", objective)
            print(f"\n[{stage_name}] working...", flush=True)
            prompt = (
                f"Client request:\n{user_message}\n\n"
                f"Current project information and prior team findings:\n"
                f"{previous_findings}\n\n"
                f"Shared implementation templates are available at: {self.TEMPLATE_LIBRARY}\n"
                "Use the closest matching template when recommending or implementing the solution.\n\n"
                f"Your task: {objective}\n"
                "Give concise findings for the Project Manager. Distinguish "
                "facts from assumptions and do not claim work has been implemented."
            )
            report = agent.client.chat(
                prompt,
                system_prompt=agent.system_instruction(),
            )
            if not report.strip():
                raise RuntimeError(f"{stage_name} returned an empty report.")
            if "connection error:" in report.lower():
                raise RuntimeError(f"{stage_name} failed: {report}")
            reports.append(f"## {stage_name}\n{report.strip()}")
            if callback:
                callback(stage_name, "completed", "Specialist findings returned to the Project Manager.")
            previous_findings += f"\n\n{reports[-1]}"

        return (
            "The Project Manager referred this request to the project team. "
            "Review the specialists' findings below, resolve conflicts, and "
            "reply to the client in plain language. Do not claim implementation "
            "or testing has happened unless the findings confirm it.\n\n"
            + "\n\n".join(reports)
        )

    def get_agent_tools(self, agent_name):
        if agent_name == "documentation":
            from Agents.Documentation import DocumentationAgent
            return DocumentationAgent.tool_definitions()
        if agent_name == "developer":
            from Agents.Development.tools import development_tool_definitions
            return development_tool_definitions()
        return []

    def get_models(self):

        if self.provider == "ollama":
            from .Clients.Ollama import OllamaClient
            return OllamaClient.list_models()

        from .Clients.Gemini import GeminiClient
        return GeminiClient.list_models()

    def is_connected(self):

        try:
            return self.get_client(
                next(iter(self.AGENT_MODELS))
            ).is_connected()

        except Exception:
            return False

    def get_configuration(self):

        return {
            "provider": self.provider,
            "agents": {
                name: config[self.provider]
                for name, config in self.AGENT_MODELS.items()
            }
        }
