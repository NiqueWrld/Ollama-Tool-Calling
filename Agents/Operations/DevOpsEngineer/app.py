from Agents.base_agent import Agent
from Agents.Shared.Tools import GIT_WRITE_TOOLS, READ_TOOLS, RUN_TOOLS, TEMPLATE_TOOLS, WRITE_TOOLS


class DevOpsEngineerAgent(Agent):
    name = "DevOps Engineer"
    responsibility = "Manages CI/CD and deployments."
    tool_names = READ_TOOLS + TEMPLATE_TOOLS + WRITE_TOOLS + RUN_TOOLS + GIT_WRITE_TOOLS
