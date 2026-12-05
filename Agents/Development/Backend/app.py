from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS, RUN_TOOLS, TEMPLATE_TOOLS, WRITE_TOOLS


class BackendDeveloperAgent(Agent):
    name = "Backend Developer"
    responsibility = "Develops APIs and application logic."
    tool_names = READ_TOOLS + TEMPLATE_TOOLS + WRITE_TOOLS + RUN_TOOLS
