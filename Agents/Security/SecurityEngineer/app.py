from Agents.base_agent import Agent
from Agents.Shared.Tools import READ_TOOLS, RUN_TOOLS


class SecurityEngineerAgent(Agent):
    name = "Security Engineer"
    responsibility = "Reviews application security."
    tool_names = READ_TOOLS + RUN_TOOLS
