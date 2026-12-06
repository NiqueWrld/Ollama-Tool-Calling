import json
import re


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
        "automation_tester": ("Automation Tester",
                              "Inspect existing tests, add missing automated tests, and run them. Then run "
                              "the program the way the client will use it (e.g. the command from the README) "
                              "and check the real output; add a test for that entry point too."),
        "code_reviewer": ("Code Reviewer", "Review the relevant project code and report issues with file and line."),
        "security_engineer": ("Security Engineer", "Review the project for security risks and run dependency audits where possible."),
        "devops_engineer": ("DevOps Engineer", "Review build, environment, and deployment setup and fix gaps."),
        "maintenance": ("Maintenance Agent", "Reproduce the reported bug, find the root cause, fix it, and confirm with tests."),
        "research": ("Research Agent", "Compare suitable technologies or approaches and recommend one."),
    }

    MAX_SPECIALIST_TOOL_ROUNDS = 8
    # Agents that write code need more rounds: write files, install, build, test.
    MAX_WRITER_TOOL_ROUNDS = 25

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
                              "Implement the application logic in the project with your tools when the client asked for it, "
                              "then run its tests and run the program itself the way the client will use it."),
        "database_engineer": ("Database Engineer", "Implement or describe any data storage the request needs."),
        "mobile_developer": None,
        "devops_engineer": None,
        "automation_tester": None,
        "qa_engineer": ("QA Engineer",
                        "Check the work against the requirements: read the files, run the tests, and run "
                        "the program the way the client will use it (e.g. the README's commands), checking "
                        "the real output. Passing unit tests alone is not enough. Give a verdict."),
        "code_reviewer": None,
        "security_engineer": None,
        "maintenance": None,
    }
    CORE_STAGES = ("business_analyst", "product_owner", "system_architect", "frontend_developer",
                   "backend_developer", "database_engineer", "qa_engineer")
    MAX_CARRIED_REPORT_CHARS = 1500

    def stage_info(self, key):
        return self.TEAM_STAGES.get(key) or self.OPTIONAL_STAGES[key]

    MAX_DOCUMENTATION_TOOL_ROUNDS = 12

    def run_specialist(self, agent, prompt, project_path, stage_name="", tools=None, executor=None,
                       max_rounds=None):
        """Let an agent use its tools on the project until it answers.

        By default the agent gets its shared project tools; pass tools and
        executor(name, arguments) to give it a different tool set.
        Returns (report, tool_log), where tool_log lists the tool calls that really ran.
        """
        from Agents.Shared.Tools import execute_tool

        if executor is None:
            def executor(name, arguments):
                return execute_tool(project_path, name, arguments, allowed=agent.tool_names)
            tools = (getattr(agent, "tools", None) or None) if project_path else None

        messages = [
            {"role": "system", "content": agent.system_instruction()},
            {"role": "user", "content": prompt},
        ]
        callback = getattr(self, "activity_callback", None)
        tool_log = []
        if max_rounds is None:
            writes = "write_project_file" in getattr(agent, "tool_names", ())
            max_rounds = self.MAX_WRITER_TOOL_ROUNDS if writes else self.MAX_SPECIALIST_TOOL_ROUNDS
        for _ in range(max_rounds):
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
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments or "{}")
                    except json.JSONDecodeError:
                        arguments = {}
                result = str(executor(name, arguments))
                target = (arguments.get("path") or arguments.get("command")
                          or arguments.get("filename") or "") if isinstance(arguments, dict) else ""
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

    # Words a user may use to name an agent, besides its full label.
    AGENT_ALIASES = {
        "business_analyst": ("business analyst", "requirements agent", "analyst"),
        "product_owner": ("product owner",),
        "scrum_master": ("scrum master",),
        "research": ("research agent", "researcher"),
        "system_architect": ("system architect", "architect"),
        "ui_ux_designer": ("ui/ux designer", "ux designer", "ui designer", "designer"),
        "frontend_developer": ("frontend developer", "front-end developer", "frontend"),
        "backend_developer": ("backend developer", "back-end developer", "backend"),
        "database_engineer": ("database engineer",),
        "mobile_developer": ("mobile developer",),
        "devops_engineer": ("devops engineer", "devops"),
        "automation_tester": ("automation tester",),
        "qa_engineer": ("qa engineer", "qa"),
        "code_reviewer": ("code reviewer", "reviewer"),
        "security_engineer": ("security engineer",),
        "maintenance": ("maintenance agent",),
    }
    ONLY_WORDS = re.compile(r"\b(only|just|nobody else|no one else|no other)\b", re.IGNORECASE)

    def named_stages(self, user_message):
        """Agents the user named in the request, in run order."""
        text = user_message.lower()
        named = set()
        for key, aliases in self.AGENT_ALIASES.items():
            # Longest aliases first, so "qa engineer" is found before "qa".
            for alias in sorted(aliases, key=len, reverse=True):
                if re.search(r"(?<![\w/-])" + re.escape(alias) + r"(?![\w/-])", text):
                    named.add(key)
                    break
        return [key for key in self.TEAM_STAGES if key in named]

    def choose_stages(self, user_message):
        """Pick the specialists for this request, in run order.

        If the user names agents and says "only"/"just", exactly those run.
        Named agents are otherwise always added to the Project Manager's choice.
        """
        named = self.named_stages(user_message)
        if named and self.ONLY_WORDS.search(user_message):
            return named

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
        chosen.update(named)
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
        if project_path:
            # Commit anything left over (e.g. minutes from the last reply) so this
            # request's work lands in a commit of its own.
            from Agents.Shared.Tools import ensure_repo, git_commit
            ensure_repo(project_path)
            git_commit(project_path, "Snapshot before: " + self._request_title(user_message))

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
                + self.template_guide(project_path)
                + self.scaffold_hint(agent, project_path) +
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

        if project_path:
            test_report = self.ensure_tests_pass(user_message, stages, previous_findings, project_path)
            if test_report:
                reports.append(test_report)

        files = execute_tool(project_path, "list_project_files", {}) if project_path else "unknown"
        if project_path:
            doc_summary = self.update_documentation(user_message, reports, files, project_path)
            reports.append(f"## Documentation Agent\n{doc_summary}")
            commit = self.commit_team_work(user_message, stages, project_path,
                                           failing="STILL FAIL" in (test_report or ""))
            reports.append(f"## Version control\n{commit}")
        return (
            "The Project Manager referred this request to the project team. "
            "Review the specialists' findings below, resolve conflicts, and reply to the "
            "client in plain language. Each report ends with the tools that really ran; "
            "trust that and the file list below over anything a report claims. Never say "
            "code was written or tests passed unless the evidence shows it.\n\n"
            + "\n\n".join(reports)
            + f"\n\n## Actual project files now\n{files}"
        )

    # Agents that change code; any of them in the team means the tests must pass.
    CODE_STAGES = ("frontend_developer", "backend_developer", "database_engineer",
                   "mobile_developer", "devops_engineer", "automation_tester", "maintenance")
    MAX_TEST_FIX_ATTEMPTS = 5

    @staticmethod
    def run_checks(project_path):
        """Run the tests and, for a web project with a build script, the build.

        Returns text starting with 'Tests passed' only when every check passed.
        """
        import shutil
        import subprocess
        from pathlib import Path
        from Agents.Shared.Tools import execute_tool

        result = execute_tool(project_path, "run_project_tests", {})
        package = Path(project_path) / "package.json"
        if not result.startswith("Tests passed") or not package.exists():
            return result
        try:
            scripts = json.loads(package.read_text(encoding="utf-8")).get("scripts", {})
        except (OSError, json.JSONDecodeError):
            return result
        if "build" not in scripts:
            return result
        try:
            build = subprocess.run([shutil.which("npm") or "npm", "run", "build"], cwd=project_path,
                                   capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired) as error:
            return f"Tests could not run: npm run build failed to start: {error}"
        if build.returncode != 0:
            output = (build.stdout + "\n" + build.stderr).strip()[-6000:]
            return (f"Tests failed (the tests pass, but 'npm run build' fails with exit "
                    f"{build.returncode}).\n{output}")
        return result + "\nBuild passed (npm run build)."

    def ensure_tests_pass(self, user_message, stages, findings, project_path):
        """Run the tests; while they fail, send a developer back to fix them.

        Only applies when the team changed code. Returns a report section, or "".
        """
        from Agents.Shared.Tools import execute_tool

        if not any(stage in self.CODE_STAGES for stage in stages):
            return ""
        callback = getattr(self, "activity_callback", None)
        result = self.run_checks(project_path)
        if not result.startswith("Tests failed") and not result.startswith("Tests could not run"):
            return f"## Test gate\n{result.splitlines()[0]}"

        # Prefer the developer who did the work; fall back to the Maintenance Agent.
        fixer_key = next((s for s in ("backend_developer", "frontend_developer", "mobile_developer",
                                      "database_engineer") if s in stages), "maintenance")
        fixer = self.get_agent(fixer_key)
        stage_name = self.stage_info(fixer_key)[0] + " (fixing tests)"
        attempts = []
        for attempt in range(1, self.MAX_TEST_FIX_ATTEMPTS + 1):
            if callback:
                callback(stage_name, "started", f"Attempt {attempt}: tests are failing.")
            print(f"\n[{stage_name}] attempt {attempt}...", flush=True)
            prompt = (
                f"Client request:\n{user_message}\n\n"
                f"Team findings so far:\n{findings[-6000:]}\n\n"
                f"Project folder: {project_path}\n"
                + self.template_guide(project_path) +
                f"The project's tests FAIL (fix attempt {attempt} of {self.MAX_TEST_FIX_ATTEMPTS}). "
                f"Test output:\n{result[-6000:]}\n\n"
                "Your task: read the failing code and tests, find the real cause, and fix it "
                "with write_project_file. Fix the program when it is wrong; change a test only "
                "if the test itself contradicts the request. Never delete or skip tests to make "
                "them pass. Then call run_project_tests and repeat until they pass. "
                "Reply in under 150 words with the cause and the fix."
            )
            report, tool_log = self.run_specialist(fixer, prompt, project_path, stage_name)
            result = self.run_checks(project_path)
            status = result.splitlines()[0] if result else "no result"
            attempts.append(f"Attempt {attempt}: {status}. {report.strip()[:400]}")
            if callback:
                callback(stage_name, "completed", status)
            if result.startswith("Tests passed"):
                break
        passed = result.startswith("Tests passed")
        verdict = ("Tests pass after fixes." if passed else
                   f"Tests STILL FAIL after {self.MAX_TEST_FIX_ATTEMPTS} fix attempts; "
                   "tell the client the work is not finished.\n" + result[-1500:])
        return "## Test gate\n" + "\n".join(attempts) + "\n\n" + verdict

    DOC_FILES = {"DECISIONS.md", "MEETING_MINUTES.md", "PROGRESS.json", "PROJECT_BRIEF.md",
                 "PROJECT_PLAN.md", "REQUIREMENTS.md", "TECHNICAL_SPEC.md", "USER_STORIES.md",
                 "README.md"}

    def project_template(self, project_path):
        """Name of the template a project was built from, or None.

        Read from the .template marker copy_template writes; for older projects,
        the template whose files the project mostly contains.
        """
        from pathlib import Path

        if not project_path:
            return None
        root, library = Path(project_path), Path(self.TEMPLATE_LIBRARY)
        marker = root / ".template"
        if marker.exists():
            name = marker.read_text(encoding="utf-8").strip()
            if (library / name).is_dir():
                return name
        if not library.exists():
            return None
        best, best_share = None, 0.0
        for template in (p for p in library.iterdir() if p.is_dir()):
            files = [p.relative_to(template) for p in template.rglob("*")
                     if p.is_file() and not {".git", "node_modules"} & set(p.parts)]
            if not files:
                continue
            share = sum((root / f).exists() for f in files) / len(files)
            if share > best_share:
                best, best_share = template.name, share
        return best if best_share >= 0.5 else None

    def template_guide(self, project_path):
        """The template's TEMPLATE_GUIDE.md for this project, ready to put in a prompt."""
        from pathlib import Path

        name = self.project_template(project_path)
        guide = Path(self.TEMPLATE_LIBRARY) / (name or "") / "TEMPLATE_GUIDE.md"
        if not name or not guide.exists():
            return ""
        return (f"This project was built from the {name} template. Its structure and rules:\n"
                f"{guide.read_text(encoding='utf-8')[:6000]}\n\n")

    def scaffold_hint(self, agent, project_path):
        """Tell a code-writing agent to start from a template when the project has no code yet."""
        from pathlib import Path

        if not project_path or "copy_template" not in getattr(agent, "tool_names", ()):
            return ""
        root = Path(project_path)
        if any(p.name not in self.DOC_FILES for p in root.iterdir() if not p.name.startswith(".")):
            return ""
        library = Path(self.TEMPLATE_LIBRARY)
        names = sorted(p.name for p in library.iterdir() if p.is_dir()) if library.exists() else []
        if not names:
            return ""
        return (
            "This project has no code yet. If one of these templates fits the request, your "
            f"FIRST step is copy_template with it: {', '.join(names)}. Then change only what "
            "the request needs. Write files from scratch only if no template fits.\n"
        )

    @staticmethod
    def _request_title(user_message):
        title = " ".join(user_message.split())
        return title if len(title) <= 72 else title[:69] + "..."

    def commit_team_work(self, user_message, stages, project_path, failing=False):
        """Commit everything the team changed for this request as one commit."""
        from Agents.Shared.Tools import git_commit

        team = ", ".join(self.stage_info(key)[0] for key in stages)
        title = ("WIP (tests failing): " if failing else "") + self._request_title(user_message)
        message = (
            f"{title}\n\n"
            f"Request: {user_message.strip()}\n"
            f"Team: {team}, Documentation Agent"
        )
        result = git_commit(project_path, message)
        callback = getattr(self, "activity_callback", None)
        if callback:
            callback("Version control", "completed", result)
        return result

    DOCUMENTATION_OBJECTIVE = (
        "Update the project documents so they record what this request decided and "
        "what was actually built."
    )

    def update_documentation(self, user_message, reports, files, project_path):
        """Final team step: the Documentation Agent writes the team's results into the project docs."""
        stage_name = "Documentation Agent"
        callback = getattr(self, "activity_callback", None)
        if callback:
            callback(stage_name, "started", self.DOCUMENTATION_OBJECTIVE)
        agent = self.get_agent("documentation", project_path)
        prompt = (
            f"Client request:\n{user_message}\n\n"
            "Team findings (each ends with the tools that really ran):\n\n"
            + "\n\n".join(reports)
            + f"\n\nActual project files now:\n{files}\n\n"
            + agent.project_status_context()
            + f"\n\nToday's date: {__import__('datetime').date.today().isoformat()}\n"
            f"Your task: {self.DOCUMENTATION_OBJECTIVE}\n"
            "1. The current documents are shown above, so do not read them again. "
            "update_document replaces the whole file: write the full new content, "
            "keeping anything still true. Call update_document once per document, "
            "several in one turn if you can.\n"
            "2. Fill in only what the findings support: PROJECT_BRIEF.md (overview, "
            "objectives, scope), REQUIREMENTS.md, USER_STORIES.md, TECHNICAL_SPEC.md "
            "(stack, architecture, real file names), PROJECT_PLAN.md (done / next), and "
            "add a row to DECISIONS.md for each real decision.\n"
            "3. Skip documents this request does not affect. Never record work as done "
            "unless the tool evidence shows it. Do not touch MEETING_MINUTES.md or PROGRESS.json; "
            "the app maintains those.\n"
            "Finish with one short line per document you changed."
        )
        report, tool_log = self.run_specialist(
            agent, prompt, project_path, stage_name,
            tools=agent.tool_definitions(), executor=agent.execute_tool,
            max_rounds=self.MAX_DOCUMENTATION_TOOL_ROUNDS,
        )
        written = sorted({entry.split("(", 1)[1].split(")", 1)[0]
                          for entry in tool_log
                          if entry.startswith(("update_document", "create_document")) and entry.endswith("ok")})
        summary = (
            "Documents updated: " + ", ".join(written) if written
            else "No documents were updated."
        )
        if callback:
            callback(stage_name, "completed", summary)
        # The Project Manager only sees what the tool log proves, not the agent's own claims.
        return summary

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
