
class AIEngine:

    TEMPLATE_LIBRARY = (
        "C:/Users/SYS-ADMIN/OneDrive - Thekwini TVET College/Desktop/"
        "Ollama Tool Calling/Lib/Templates"
    )

    # Select AI provider: "ollama" or "gemini"
    PROVIDER = "gemini"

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

    # agent key -> (module, class name). Specialists all use the "developer" model.
    AGENT_CLASSES = {
        "project_manager": ("Agents.Management.ProjectManager", "ProjectManager"),
        "documentation": ("Agents.Documentation", "DocumentationAgent"),
        "scrum_master": ("Agents.Management.ScrumMaster", "ScrumMasterAgent"),
        "product_owner": ("Agents.Management.ProductOwner", "ProductOwnerAgent"),
        "business_analyst": ("Agents.Analysis.BusinessAnalyst", "BusinessAnalystAgent"),
        "research": ("Agents.Analysis.Research", "ResearchAgent"),
        "system_architect": ("Agents.Architecture.SystemArchitect", "SystemArchitectAgent"),
        "ui_ux_designer": ("Agents.Design.UIUXDesigner", "UIUXDesignerAgent"),
        "frontend_developer": ("Agents.Development.Frontend", "FrontendDeveloperAgent"),
        "backend_developer": ("Agents.Development.Backend", "BackendDeveloperAgent"),
        "database_engineer": ("Agents.Development.Database", "DatabaseEngineerAgent"),
        "mobile_developer": ("Agents.Development.Mobile", "MobileDeveloperAgent"),
        "qa_engineer": ("Agents.Quality.QAEngineer", "QAEngineerAgent"),
        "automation_tester": ("Agents.Quality.AutomationTester", "AutomationTesterAgent"),
        "code_reviewer": ("Agents.Quality.CodeReviewer", "CodeReviewerAgent"),
        "security_engineer": ("Agents.Security.SecurityEngineer", "SecurityEngineerAgent"),
        "devops_engineer": ("Agents.Operations.DevOpsEngineer", "DevOpsEngineerAgent"),
        "maintenance": ("Agents.Operations.Maintenance", "MaintenanceAgent"),
    }

    # Specialists the Project Manager may add to the team when a request needs them.
    OPTIONAL_STAGES = {
        "scrum_master": ("Scrum Master", "Break the work into a sprint plan with owners, track blockers, and suggest next steps."),
        "ui_ux_designer": ("UI/UX Designer", "Describe the screens, user flow and accessibility needs."),
        "mobile_developer": ("Mobile Developer", "Identify mobile-specific work, inspect the project, and implement it if asked."),
        "automation_tester": ("Automation Tester", "Inspect existing tests, add missing automated tests, and run them."),
        "code_reviewer": ("Code Reviewer", "Review the relevant project code and report issues with file and line."),
        "security_engineer": ("Security Engineer", "Review the project for security risks and run dependency audits where possible."),
        "devops_engineer": ("DevOps Engineer", "Review build, environment, and deployment setup and fix gaps."),
        "maintenance": ("Maintenance Agent", "Reproduce the reported bug, find the root cause, fix it, and confirm with tests."),
        "research": ("Research Agent", "Compare suitable technologies or approaches and recommend one."),
    }

    MAX_SPECIALIST_TOOL_ROUNDS = 8

    def get_agent(self, agent_name, project_path=None):
        cache_key = (agent_name, str(project_path) if project_path else None)
        if cache_key in self.agents:
            return self.agents[cache_key]

        if agent_name not in self.AGENT_CLASSES:
            raise ValueError(f"No agent implementation for: {agent_name}")

        client_name = (
            agent_name
            if agent_name in {"project_manager", "documentation"}
            else "developer"
        )
        client = self.get_client(client_name)

        import importlib
        module_name, class_name = self.AGENT_CLASSES[agent_name]
        agent_class = getattr(importlib.import_module(module_name), class_name)
        if agent_name == "documentation":
            agent = agent_class(client, project_path)
        else:
            agent = agent_class(client)

        if client_name == "developer":
            from Agents.Shared.Tools import tool_definitions
            agent.tools = tool_definitions(agent.tool_names)
        self.agents[cache_key] = agent
        return agent

    # Every specialist stage, in the order they run. The Project Manager picks
    # which ones a request needs; CORE_STAGES is the fallback if it cannot.
    TEAM_STAGES = {
        "business_analyst": ("Requirements Agent / Business Analyst",
                             "Clarify the client's needs, separate confirmed requirements from unknowns, and identify essential questions."),
        "product_owner": ("Product Owner", "Prioritize the confirmed needs and explain the value and order of the work."),
        "scrum_master": None,
        "research": None,
        "system_architect": ("System Architect",
                             "Recommend a suitable approach and file structure, noting risks and important decisions."),
        "ui_ux_designer": None,
        "frontend_developer": ("Frontend Developer",
                               "Implement the user-facing work in the project with your tools when the client asked for it; otherwise list the steps."),
        "backend_developer": ("Backend Developer",
                              "Implement the application logic in the project with your tools when the client asked for it, then run its tests."),
        "database_engineer": ("Database Engineer", "Implement or describe any data storage the request needs."),
        "mobile_developer": None,
        "devops_engineer": None,
        "automation_tester": None,
        "qa_engineer": ("QA Engineer",
                        "Check the work against the requirements by reading the files and running the tests; give a verdict."),
        "code_reviewer": None,
        "security_engineer": None,
        "maintenance": None,
    }
    CORE_STAGES = ("business_analyst", "product_owner", "system_architect", "frontend_developer",
                   "backend_developer", "database_engineer", "qa_engineer")
    MAX_CARRIED_REPORT_CHARS = 1500

    def stage_info(self, key):
        return self.TEAM_STAGES.get(key) or self.OPTIONAL_STAGES[key]

    def run_specialist(self, agent, prompt, project_path, stage_name=""):
        """Let a specialist use its tools on the project until it answers.

        Returns (report, tool_log), where tool_log lists the tool calls that really ran.
        """
        from Agents.Shared.Tools import execute_tool

        messages = [
            {"role": "system", "content": agent.system_instruction()},
            {"role": "user", "content": prompt},
        ]
        tools = (getattr(agent, "tools", None) or None) if project_path else None
        callback = getattr(self, "activity_callback", None)
        tool_log = []
        for _ in range(self.MAX_SPECIALIST_TOOL_ROUNDS):
            response = agent.client.chat_with_messages(messages, tools)
            if "error" in response:
                return response["error"], tool_log
            message = response.get("message", {})
            calls = message.get("tool_calls") or []
            messages.append({"role": "assistant", "content": message.get("content") or "",
                             **({"tool_calls": calls} if calls else {})})
            if not calls:
                return message.get("content") or "", tool_log
            for call in calls:
                function = call.get("function", {})
                name = function.get("name", "")
                arguments = function.get("arguments", {})
                if callback:
                    callback(f"{stage_name} tool: {name}", "started", "Specialist tool invoked.")
                result = execute_tool(project_path, name, arguments, allowed=agent.tool_names)
                target = arguments.get("path") or arguments.get("command") or "" if isinstance(arguments, dict) else ""
                outcome = "error" if result.startswith(("Error", "Command blocked")) else "ok"
                if name in ("run_project_command", "run_project_tests"):
                    outcome = result.splitlines()[0][:80] if result else outcome
                tool_log.append(f"{name}({target}) -> {outcome}")
                messages.append({"role": "tool", "tool_name": name, "content": result})
                if callback:
                    callback(f"{stage_name} tool: {name}", "completed", result[:300])
        messages.append({"role": "user", "content": "Stop using tools now and give your final findings."})
        response = agent.client.chat_with_messages(messages)
        return response.get("error") or response.get("message", {}).get("content", ""), tool_log

    def choose_stages(self, user_message):
        """Ask the Project Manager which specialists this request needs, in run order."""
        project_manager = self.get_agent("project_manager")
        options = "\n".join(f"- {key}: {self.stage_info(key)[0]}" for key in self.TEAM_STAGES)
        reply = project_manager.client.chat(
            f"Request:\n{user_message}\n\nSpecialists:\n{options}",
            system_prompt=(
                "Pick the smallest set of specialists that can fully handle this request. "
                "Skip anyone whose work does not apply (e.g. no frontend or database for a "
                "command-line tool). Include a developer if code must be written, and a "
                "tester if code changes. Reply with their keys separated by commas. No other text."
            ),
        )
        chosen = {key.strip().lower() for key in reply.replace("\n", ",").split(",")}
        stages = [key for key in self.TEAM_STAGES if key in chosen]
        return stages or list(self.CORE_STAGES)

    def prepare_team_context(self, user_message, project_path):
        from Agents.Shared.Tools import execute_tool

        project_manager = self.get_agent("project_manager")
        if not project_manager.should_delegate(user_message):
            return None

        documentation_agent = self.get_agent("documentation", project_path)
        previous_findings = documentation_agent.project_status_context()
        callback = getattr(self, "activity_callback", None)
        stages = self.choose_stages(user_message)
        if callback:
            callback("Project Manager", "completed", "Team chosen: " + ", ".join(stages))

        reports = []
        for agent_name in stages:
            stage_name, objective = self.stage_info(agent_name)
            agent = self.get_agent(agent_name)
            if callback:
                callback(stage_name, "started", objective)
            print(f"\n[{stage_name}] working...", flush=True)
            prompt = (
                f"Client request:\n{user_message}\n\n"
                f"Current project information and prior team findings:\n"
                f"{previous_findings}\n\n"
                f"Shared implementation templates are available at: {self.TEMPLATE_LIBRARY}\n\n"
                f"Your task: {objective}\n"
                f"Project folder: {project_path}\n"
                f"Your tools: {', '.join(agent.tool_names)}. Call them to inspect the real "
                "project (and change it, if your tools allow and the task needs it) instead "
                "of guessing. Never describe tool use you did not actually perform.\n"
                "Give concise findings for the Project Manager (under 300 words). "
                "Only claim work is done if a tool result confirmed it."
            )
            report, tool_log = self.run_specialist(agent, prompt, project_path, stage_name)
            if not report.strip():
                report = "(no written findings)"
            if "connection error:" in report.lower():
                raise RuntimeError(f"{stage_name} failed: {report}")
            evidence = (
                "Tools actually run: " + "; ".join(tool_log)
                if tool_log else
                "Tools actually run: NONE. Treat any claim of files written or tests run as unverified."
            )
            reports.append(f"## {stage_name}\n{report.strip()}\n\n[{evidence}]")
            if callback:
                callback(stage_name, "completed", evidence[:300])
            short = report.strip()
            if len(short) > self.MAX_CARRIED_REPORT_CHARS:
                short = short[:self.MAX_CARRIED_REPORT_CHARS] + " [...]"
            previous_findings += f"\n\n## {stage_name}\n{short}\n[{evidence}]"

        files = execute_tool(project_path, "list_project_files", {}) if project_path else "unknown"
        return (
            "The Project Manager referred this request to the project team. "
            "Review the specialists' findings below, resolve conflicts, and reply to the "
            "client in plain language. Each report ends with the tools that really ran; "
            "trust that and the file list below over anything a report claims. Never say "
            "code was written or tests passed unless the evidence shows it.\n\n"
            + "\n\n".join(reports)
            + f"\n\n## Actual project files now\n{files}"
        )

    def get_agent_tools(self, agent_name):
        if agent_name == "documentation":
            from Agents.Documentation import DocumentationAgent
            return DocumentationAgent.tool_definitions()
        if agent_name == "developer":
            from Agents.Development.tools import development_tool_definitions
            return development_tool_definitions()
        if agent_name in self.AGENT_CLASSES:
            from Agents.Shared.Tools import tool_definitions
            module_name, class_name = self.AGENT_CLASSES[agent_name]
            import importlib
            agent_class = getattr(importlib.import_module(module_name), class_name)
            return tool_definitions(getattr(agent_class, "tool_names", ()))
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
