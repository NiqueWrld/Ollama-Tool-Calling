# Agent workflow

The user interacts only with the Project Manager. It routes each request to one
specialist, gathers the specialist's report and tool results, then delivers the
final response. Specialist messages stay internal.

The selected specialist handles the task using the shared Ollama model,
conversation history, and workspace tools. This keeps one agent responsible for
changes instead of having several agents make conflicting edits.
For Python projects with third-party dependencies, the specialist records them
in `requirements.txt`, sets up a project-local `.venv`, and uses that
environment to run the project and its tests.

The Project Manager uses the recent conversation context when assigning
follow-up requests. If it cannot identify exactly one specialist, the app
reports the routing error rather than silently choosing a default.

Each role has its own Python module and class. Specialist classes share the
common behavior in `base_agent.py`; the registry in `roles.py` supplies the
available specialists to the Project Manager.

| Agent | Responsibility |
| --- | --- |
| Project Manager | Coordinates agents and assigns tasks |
| Scrum Master | Plans sprints, stand-ups, and retrospectives |
| Product Owner | Prioritizes product features |
| Business Analyst | Analyzes requirements and creates user stories |
| System Architect | Designs system architecture |
| UI/UX Designer | Creates wireframes and UI specifications |
| Frontend Developer | Builds frontend interfaces |
| Backend Developer | Develops APIs and application logic |
| Database Engineer | Designs schemas and manages migrations |
| Mobile Developer | Develops mobile applications |
| QA Engineer | Tests functionality and identifies defects |
| Automation Tester | Writes and runs automated tests |
| Security Engineer | Reviews application security |
| DevOps Engineer | Manages CI/CD and deployments |
| Documentation Agent | Maintains project documentation |
| Code Reviewer | Reviews code quality and standards |
| Maintenance Agent | Investigates bugs and proposes fixes |
| Research Agent | Researches technologies and solutions |